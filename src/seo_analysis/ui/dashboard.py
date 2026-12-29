"""Sherlock project identities, pinned GSC snapshots and dashboard report queries."""
from collections import defaultdict
import csv
from datetime import date, timedelta
from hashlib import sha256
import json
from threading import Lock
from urllib.parse import urlencode

from seo_analysis.ui.dashboard_summary import overview
from seo_analysis.ui.report_context import ReportContext, ordered_columns, selected_rows
from fastapi import HTTPException, Request
from fastapi.responses import RedirectResponse
from starlette.concurrency import run_in_threadpool
from starlette.datastructures import UploadFile

from seo_analysis.core import tools
from seo_analysis.research.performance import metrics, snapshot
from seo_analysis.research.owned import aligned, mapping, window
from seo_analysis.ui.keyword_routes import table_export
from seo_analysis.ui.seo_reports import publish, report_url
from seo_analysis.ui.uploads import export_form

TOOL = "studio.gsc"
FILE = "performance.json"
LABELS = {"clicks": "Clicks", "impressions": "Impressions", "ctr": "CTR (%)", "position": "Avg. position"}


def portfolio(history):
    # Additive Sherlock namespace. Existing history remains the owner of project deletion.
    with history.transaction() as db:
        db.execute("""CREATE TABLE IF NOT EXISTS studio_projects (
            project TEXT PRIMARY KEY REFERENCES projects(name) ON DELETE CASCADE ON UPDATE CASCADE,
            uid TEXT UNIQUE NOT NULL)""")
        db.execute("""CREATE TABLE IF NOT EXISTS studio_targets (
            project TEXT, target TEXT, uid TEXT UNIQUE NOT NULL, PRIMARY KEY(project,target),
            FOREIGN KEY(project,target) REFERENCES targets(project,name) ON DELETE CASCADE ON UPDATE CASCADE)""")
        db.execute("INSERT OR IGNORE INTO studio_projects SELECT name, lower(hex(randomblob(16))) FROM projects")
        db.execute("INSERT OR IGNORE INTO studio_targets SELECT project,name,lower(hex(randomblob(16))) FROM targets")
        projects = {r["project"]: dict(r, targets=[], audit=None, source=None) for r in db.execute(
            "SELECT * FROM studio_projects ORDER BY project")}
        for card in projects.values():
            card.update(gsc=None, ga4=None, campaigns=0)
        for row in db.execute("SELECT project,service,property_id FROM google_connections"):
            if row["project"] in projects and row["service"] in ("gsc", "ga4"):
                projects[row["project"]][row["service"]] = dict(row)
        for row in db.execute("""SELECT f.project,f.state,f.started FROM studio_refresh_runs f
                JOIN google_connections g ON f.project=g.project AND f.service=g.service AND f.property_id=g.property_id
                WHERE f.service='gsc' ORDER BY f.started,f.rowid"""):
            if row["project"] in projects:
                projects[row["project"]]["recent_update"] = dict(row)
        for row in db.execute("SELECT project,next_day,cadence FROM studio_refresh WHERE service='gsc'"):
            if row["project"] in projects:
                projects[row["project"]]["refresh_plan"] = dict(row)
        for row in db.execute("SELECT project,count(*) AS n FROM tracking_campaigns GROUP BY project"):
            projects[row["project"]]["campaigns"] = row["n"]
        for r in db.execute("SELECT targets.project,uid,url FROM targets JOIN studio_targets ON name=target "
                            "AND targets.project=studio_targets.project"):
            projects[r["project"]]["targets"].append(dict(r))
        for r in db.execute("""SELECT project,tool,id,finished,status,manifest FROM runs
                WHERE archived=0 AND tool IN (?,?,?) ORDER BY started DESC,id""",
                            (tools.AUDIT.id, TOOL, tools.SEARCH_ANALYTICS.id)):
            if r["project"] in projects:
                kind = "audit" if r["tool"] == tools.AUDIT.id else "source"
                card = projects[r["project"]]
                run = json.loads(r["manifest"])
                if str(run["parameters"].get("workflow","")).startswith("studio:"):
                    continue
                if kind == "source" and r["status"] not in ("succeeded", "partial"):
                    continue
                if kind == "source" and card["gsc"] and (
                        card["gsc"]["property_id"] != run["parameters"].get("property")
                        or r["status"] != "succeeded" or run["parameters"].get("partial")):
                    continue
                if card[kind] is None:
                    card[kind] = dict(r, counts=run["counts"], params=run["parameters"])
        return projects


def project_cards(history, order):
    cards = list(portfolio(history).values())
    for card in cards:
        params = card["source"]["params"] if card["source"] else {}
        card["change"] = (params.get("trend") or {}).get("change")
        card["clicks"] = (params.get("summary") or {}).get("clicks")
        card["latest"] = params.get("observed")
        card["mapping"] = mapping(card["targets"], params.get("property"), card["gsc"])
    if order in ("change", "clicks", "latest", "campaigns"):
        cards.sort(key=lambda c: c[order] or ("" if order == "latest" else 0), reverse=order != "change")
        cards.sort(key=lambda c: c[order] is None)
    return cards


def snapshot_bytes(run, filename, artifact):
    try:
        raw = artifact(run,filename).read_bytes()
    except (OSError,HTTPException):
        raise HTTPException(404,"Snapshot unavailable. Restore the original file or select another snapshot.") from None
    digest = sha256(raw).hexdigest()
    expected = run["manifest"]["parameters"].get("snapshot_sha256")
    if expected and digest!=expected:
        raise HTTPException(409,"Snapshot contents changed. Restore the original file before using this report.")
    return raw,digest


def parse_snapshot(raw,run):
    try:
        data = json.loads(raw)
        meta = data["source"]
        prop = run["manifest"]["parameters"].get("property")
        if not isinstance(meta,dict) or (prop and meta.get("property")!=prop):
            raise ValueError
        for key in ("daily","pages","pairs","queries","landing","rows"):
            if key in data and (not isinstance(data[key],list) or any(not isinstance(r,dict) for r in data[key])):
                raise ValueError
        return data
    except (ValueError,TypeError,KeyError,RecursionError):
        raise HTTPException(409,"Snapshot unreadable or property mismatch. Restore the original file.") from None


def catalog(history, project):
    with history.transaction() as db:
        records = db.execute("""SELECT id,manifest,status,started,tool FROM runs
            WHERE project=? AND archived=0 AND status IN ('succeeded','partial') AND tool IN (?,?,?)
            ORDER BY started DESC,id""", (project, TOOL, tools.IMPORT.id, tools.SEARCH_ANALYTICS.id)).fetchall()
    choices = {}
    for r in records:
        params = json.loads(r["manifest"])["parameters"]
        if str(params.get("workflow","")).startswith("studio:"):
            continue
        if r["tool"] == tools.IMPORT.id and params.get("kind") != "gsc":
            continue
        label = params.get("property") or params.get("provider") or "Search Console"
        choices[r["id"]] = dict(property=params.get("property"), native=r["tool"] == TOOL, started=r["started"], status="partial" if params.get("partial") else r["status"],
                                label=f"{label} · {params.get('observed') or r['started'][:10]} · {r['id'][:7]}")
    return choices


def save(history, project, fields, files):
    data = snapshot(fields.get("property", "").strip(), fields.get("start", ""), fields.get("end", ""), files)
    meta = data["source"]
    identity = json.dumps([TOOL, project, meta], sort_keys=True)
    counts = {key: len(data.get(key, [])) for key in ("daily", "pages", "pairs")}
    summary = metrics(data.get("daily", []))
    return publish(history, project, identity, TOOL, FILE, data, meta | {"summary": summary, "trend": window(data)}, counts)


def build_view(project, source, data, args):
    meta = data["source"]
    daily, pages = data.get("daily", []), data.get("pages", [])
    # Older API/CSV detail is never used as a property total.
    legacy = data.get("rows", [])
    if legacy:
        pages = [r for r in legacy if r.get("url")]
    def parse(value):
        try:
            return date.fromisoformat(value)
        except (ValueError, TypeError):
            raise HTTPException(400, "Invalid reporting date.") from None

    end = meta.get("observed") or ""
    start = meta.get("period_start") or end
    left, right = args.get("start") or start, args.get("end") or end
    if not start or not end:
        raise HTTPException(422, "This source needs reporting dates. Import a dated CSV.")
    if not parse(start) <= parse(left) <= parse(right) <= parse(end) or (parse(right)-parse(left)).days > 3660:
        raise HTTPException(400, "Choose dates inside this snapshot, up to ten years.")
    if not meta.get("period_start") and legacy:
        left = start
    metric = args.get("metric", "clicks")
    order = args.get("order_by", "clicks")
    direction = args.get("direction", "desc")
    columns = ordered_columns(args, LABELS)
    if metric not in LABELS or order not in [*LABELS, "url"] or direction not in ("asc", "desc"):
        raise HTTPException(400, "Unknown measurement or sort.")
    dates = {r["date"]: r for r in daily}
    days = [(parse(left)+timedelta(days=i)).isoformat() for i in range((parse(right)-parse(left)).days+1)]
    samples = [dates[d] for d in days if d in dates]
    daily_values = {d: metrics([dates[d]]) for d in days if d in dates}
    trend = [(d,daily_values.get(d,{}).get(metric)) for d in days] if daily else []
    peak = max((v for d, v in trend if v is not None), default=0) or 1
    before = [(parse(d)-timedelta(days=len(days))).isoformat() for d in days]
    comparison = None
    if (not meta.get("partial") and not meta.get("capped") and len(samples) == len(days)
            and all(d in dates for d in before)):
        comparison = metrics([dates[d] for d in before])
    term = args.get("q", "").strip()
    window_only = bool(pages and not pages[0].get("date") and (left, right) != (start, end))
    groups = defaultdict(list)
    for row in pages:
        if not window_only and left <= (row.get("date") or left) <= right and term.casefold() in row["url"].casefold():
            groups[row["url"]].append(row)
    rows = [dict(url=url, key=sha256(url.encode()).hexdigest()[:20], evidence=group,
                 **metrics(group)) for url, group in sorted(groups.items())]
    rows.sort(key=lambda r: r[order] if r[order] is not None else 0, reverse=direction == "desc")
    rows.sort(key=lambda r: r[order] is None)
    selected = {r["key"] for r in rows}.intersection(args.getlist("pick"))
    try:
        page = max(1, min(int(args.get("page", 1)), (len(rows)+24)//25))
    except ValueError:
        raise HTTPException(400, "Invalid page.") from None
    shown = rows[(page-1)*25:page*25]
    state = dict(project=project, source=source, start=left, end=right, metric=metric, q=term,
                 order_by=order, direction=direction, col=columns, pick=sorted(selected), page=page)
    if args.get("ranking_scope"):
        state["ranking_scope"] = args["ranking_scope"]
    def link(**changes):
        return "/seo/dashboard?" + urlencode(state | changes, doseq=True)
    def range_link(first, last):
        return link(start=first.isoformat(),end=last.isoformat(),page=1,pick=[])+"#search-console"

    first, last = parse(start), parse(end)
    ranges = []
    for count in (7, 28, 90):
        if (last-first).days >= count:
            anchor = last-timedelta(days=count-1)
            ranges.append((f"Last {count} days",range_link(anchor,last),parse(left)==anchor and right==end))
    ranges.append(("Full period",range_link(first,last),left==start and right==end))
    width = timedelta(days=len(days))
    steps = [
        ("Earlier period",range_link(parse(left)-width,parse(right)-width) if parse(left)-first>=width else ""),
        ("Later period",range_link(parse(left)+width,parse(right)+width) if last-parse(right)>=width else ""),
    ]
    segments = []
    for i, (_, value) in enumerate(trend):
        if value is None:
            continue
        if not i or trend[i-1][1] is None:
            segments.append([])
        x = 500 if len(trend)==1 else round(1000*i/(len(trend)-1), 2)
        y = 5+150*(value-1)/max(1,peak-1) if metric=="position" else 155-150*value/peak
        segments[-1].append((x,round(y,2)))
    curves = {}
    if daily:
        for column in LABELS:
            points = [daily_values.get(day,{}).get(column) for day in days]
            top = max((v for v in points if v is not None),default=0) or 1
            lines = []
            for i,value in enumerate(points):
                if value is None:
                    continue
                if not i or points[i-1] is None:
                    lines.append([])
                # In a position chart the best rank belongs at the top.
                y = 3+56*(value-1)/max(1,top-1) if column=="position" else 59-56*value/top
                lines[-1].append((round(1+398*i/(len(points)-1),2) if len(points)>1 else 200,
                                  round(y,2)))
            curves[column] = lines
    scope = ReportContext("dashboard", project, source, target=meta.get("property"),
                          period=f"{left} – {right}", comparison=before[0] if comparison else "",
                          filters=term)
    return dict(curves=curves,segments=segments, ranges=ranges, steps=steps, scope=scope, meta=meta, source=source, start=start, end=end, state=state, metrics=metrics(samples),
                previous=comparison, prior=before[0], trend=trend, peak=peak, missing=len(days)-len(samples),
                columns=columns, labels=LABELS, rows=rows, shown=shown, picked=selected,
                carried=selected.difference(r["key"] for r in shown), window_only=window_only,
                href=link, legacy=bool(legacy), has_pages=bool(pages))


def review_window(history, project, source, data, view, detail, artifact):
    # Load optional Analytics evidence only for a matching property and project.
    from seo_analysis.ui.insights import labels, report
    interval = window(data, view["state"]["start"], view["state"]["end"])
    start = interval["start"] if interval else view["state"]["start"]
    end = interval["end"] if interval else view["state"]["end"]
    connection = history.google_connection(project, "ga4")
    bound = history.google_connection(project, "gsc")
    prop = data["source"].get("property")
    status = mapping(history.targets(project), prop, bound)
    ga, gid = {}, "off"
    if status in ("Matches project website", "No project website to check"):
        for key, item in labels(history, project).items():
            if item["status"] != "succeeded" or (connection and item["property"] != connection["property_id"]):
                continue
            try:
                run = detail(key)
                raw,_ = snapshot_bytes(run,FILE if item["native"] else "dataset.json",artifact)
                payload = parse_snapshot(raw,run)
                meta = payload["source"]
                if not (meta.get("period_start", "") <= start <= end <= meta.get("observed", "")):
                    continue
                if aligned(data["source"], meta) and meta.get("channel") == "google / organic":
                    ga, gid = payload, key
                    break
            except (HTTPException, OSError, KeyError, ValueError):
                continue
    scoped = dict(project=project, source=source, ga4_source=gid, start=start, end=end, sort="decline")
    for field in ("start","end","metric","ranking_scope","order_by","direction","q","col","page"):
        scoped["board_"+field] = view["state"].get(field)
    def link(**extra):
        return report_url("organic-traffic-insights", **(scoped | extra))

    # Period-wide page totals cannot explain a shorter window.
    pages = data.get("pages", [])
    detail_data = data if pages and pages[0].get("date") else {"source": data["source"]}
    evidence = report(detail_data, ga, start, end, "", "", False)
    losses = sorted((r for r in evidence["rows"] if r["change"] is not None and r["change"] < 0),
                    key=lambda row: row["change"])
    return dict(interval=interval, mapping=status, losses=losses[:5], insights_link=link,
                comparable_pages=sum(r["change"] is not None for r in evidence["rows"]),
                ga=evidence["ga"], ga_total=evidence["ga_total"], ga_matched=evidence["comparable"])


def register_dashboard(app, history, render, detail, artifact_path, verify_token):
    # Keep at most one parsed snapshot per local server. Check the project and file
    # on every request so deletion, replacement and archive changes take effect.
    cache_lock = Lock()
    cached = {}

    def read_snapshot(project, source, filename):
        run = detail(source)
        raw,digest = snapshot_bytes(run,filename,artifact_path)
        key = (project, source, digest)
        with cache_lock:
            if key not in cached:
                parsed = parse_snapshot(raw,run)
                cached.clear()
                cached[key] = parsed
            data = cached[key]
            return dict(data, source=dict(data["source"]))

    @app.post("/seo/dashboard/import")
    async def upload(request: Request):
        async with export_form(request, max_files=3) as fields:
            verify_token(fields.get("token"))
            project = fields.get("project")
            if not isinstance(project, str) or project not in portfolio(history):
                raise HTTPException(404, "Unknown project.")
            files = [await f.read() for f in fields.getlist("file") if isinstance(f, UploadFile) and f.filename]
            try:
                values = {k: str(fields.get(k, "")) for k in ("property", "start", "end")}
                source = await run_in_threadpool(save, history, project, values, files)
            except (ValueError, csv.Error) as exc:
                return render("seo_report", report="dashboard", title="SEO Dashboard",
                              project=project, selected={"name": project}, choices={},
                              card=portfolio(history)[project], import_error=str(exc), status_code=400,
                              overview=overview(history, project, detail, artifact_path))
        return RedirectResponse(report_url("dashboard", project=project, source=source), 303)

    def dashboard(request, project):
        args = request.query_params
        projects = portfolio(history)
        if not project:
            if args.get("source") and len(projects) != 1:
                raise HTTPException(404, "Select the owning project.")
            if not projects:
                return render("seo_report", report="dashboard", title="SEO Dashboard",
                              project="", selected=None, choices={}, overview={})
            # Use the same default as the Sherlock project selector. Pin it on reload.
            project = history.projects()[0]["name"]
            if not args.get("source"):
                params = [(k, v) for k, v in args.multi_items() if k != "project"]
                return RedirectResponse("/seo/dashboard?" + urlencode(
                    [("project", project), *params]), 303)
        # Snapshot progress before reading the catalog. A completion during rendering must
        # leave either a polling progress page or a redirect to a fully published result.
        sync = dict(app.state.owned_jobs.get(project) or {}) or None
        choices = catalog(history, project)
        bound = history.google_connection(project, "gsc")
        source = args.get("source") or next(
            (k for k, v in choices.items() if v["status"] == "succeeded"
             and (not bound or v["property"] == bound["property_id"])),
            "" if bound else next(iter(choices), ""))
        mode = args.get("google","")
        job = app.state.google_jobs.get(args.get("connect"))
        if job and (job["project"]!=project or job["service"]!="gsc"):
            raise HTTPException(404,"Unknown connection for this project.")
        if sync and sync["service"]!="gsc":
            sync = None
        if sync and sync.get("binding") and (not bound or bound["property_id"]!=sync["binding"]):
            sync = None
        if mode=="sync" and sync and sync["state"]=="ready" and sync["result"] in choices:
            return RedirectResponse(report_url("dashboard",project=project,source=sync["result"],google="ready"),303)
        from seo_analysis.ui.owned_sync import reporting_end
        end_day = reporting_end()
        activity = app.state.owned_refresh.status(project,"gsc") if bound else None
        targets = history.targets(project)
        access = dict(mode=mode,auth=job,bound=bound,sync=sync,activity=activity,
            connection_error=args.get("error") or ("Connection expired. Try again." if args.get("connect") and not job else ""),
            property_matches={prop:mapping(targets,prop) for prop in job["available"]} if job else {},
            binding_status=mapping(targets,bound["property_id"]) if bound else "",
            from_day=end_day-timedelta(days=55),through_day=end_day)
        view = {}
        if source:
            if source not in choices:
                raise HTTPException(404, "Unknown project snapshot.")
            if not args.get("source") or not args.get("project"):
                params = args.multi_items()
                params = [(k, v) for k, v in params if k not in ("project", "source")]
                return RedirectResponse("/seo/dashboard?" + urlencode(
                    [("project", project), ("source", source), *params]), 303)
            data = read_snapshot(project,source,FILE if choices[source]["native"] else "dataset.json")
            if not data["source"].get("observed"):
                params = detail(source)["manifest"]["parameters"]
                data["source"].update(period_start=params.get("start"), observed=params.get("end"))
            if choices[source]["status"] == "partial":
                data["source"]["partial"] = True
            view = build_view(project, source, data, args)
            access["behind"] = max(0,(end_day-date.fromisoformat(view["end"])).days)
            if args.get("export"):
                state = view["state"]
                rows = view["rows"]
                if args.get("subset") == "selected":
                    rows = selected_rows(rows, "key", args.getlist("pick"))
                cols = view["columns"]
                return table_export("gsc-pages", ["Page", *[LABELS[k] for k in cols],
                                    "Property", "From", "To", "Snapshot"],
                                    ([r["url"], *[r[k] for k in cols], view["meta"].get("property"),
                                      state["start"], state["end"], source] for r in rows), args["export"])
            view.update(review_window(history, project, source, data, view, detail, artifact_path))
        return render("seo_report", report="dashboard", title="SEO Dashboard", project=project,
                      selected={"name": project}, card=projects[project], choices=choices, access=access,
                      overview=overview(history, project, detail, artifact_path, args.get("ranking_scope", "")), **view)
    return dashboard
