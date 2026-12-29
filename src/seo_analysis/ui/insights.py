"""Sherlock source bindings, historical snapshots and Organic Traffic Insights."""
import sqlite3
from collections import Counter, defaultdict
from datetime import date, timedelta

from fastapi import HTTPException, Request
from fastapi.responses import RedirectResponse

from seo_analysis.core import tools
from seo_analysis.core.urls import url_key
from seo_analysis.research.performance import metrics
from seo_analysis.research.search_diagnostics import annotate, EXPORT_FIELDS, SIGNALS
from seo_analysis.research.owned import aligned, contains, delta, mapping
from seo_analysis.storage.keyword_store import KeywordStore
from seo_analysis.ui.dashboard import FILE, catalog, parse_snapshot, snapshot_bytes
from seo_analysis.ui.keyword_routes import table_export
from seo_analysis.ui.investigation import inspect_samples, query_case, review_key, saved_reviews, subsequent_audit, later_search
from seo_analysis.ui.owned_sync import ANALYTICS, reporting_end
from seo_analysis.ui.owned_refresh import OwnedRefresh, UpdateBusy
from seo_analysis.ui.seo_reports import report_url

REPORT = "organic-traffic-insights"


def labels(history, project):
    results = {}
    for r in history.list_runs(project, archived=False):
        if r["tool"] not in {ANALYTICS, tools.GA4_LANDING_PAGES.id, tools.IMPORT.id}:
            continue
        if r["status"] not in ("succeeded", "partial"):
            continue
        params = history.show(r["id"])["manifest"]["parameters"]
        if r["tool"] == tools.IMPORT.id and params.get("kind") != "ga4":
            continue
        if str(params.get("workflow", "")).startswith("studio:"):
            continue
        results[r["id"]] = dict(native=r["tool"] == ANALYTICS, property=params.get("property"),
                                status="partial" if params.get("partial") else r["status"],
                                label=f"{params.get('property','GA4')} · {params.get('observed') or r['started'][:10]} · {r['id'][:7]}")
    return results


def totals(rows, field):
    values = [r.get(field) for r in rows]
    return sum(values) if values and None not in values else None


def report(data, analytics, start, end, page, term, query_mode):
    meta = data.get("source", {})
    ga = analytics.get("source", {})
    fallback = data.get("rows", [])
    daily = data.get("daily", [])
    landings = analytics.get("landing", analytics.get("rows", []))
    base = meta or ga
    first = base.get("period_start") or base.get("observed", "")
    last = base.get("observed", "")
    start, end = start or first, end or last
    prior = ""
    if first and last:
        try:
            a,b = date.fromisoformat(start),date.fromisoformat(end)
            if not first <= start <= end <= last or a>b:
                raise ValueError
            prior = (a-(b-a)-timedelta(days=1)).isoformat()
        except (ValueError, OverflowError):
            raise HTTPException(400, "Choose a period inside the GSC snapshot.") from None
    def in_scope(row, source):
        if row.get("date"):
            return start <= row["date"] <= end
        return (source.get("period_start") or source.get("observed",""), source.get("observed","")) == (start,end)

    def eligible(source):
        return bool(source.get("period_start") and source.get("observed")
                    and source["period_start"] <= start <= end <= source["observed"])

    origin = ga.get("landing_origin","")
    comparable = bool(analytics.get("allow_join", True) and aligned(meta, ga) and not (ga.get("partial") or ga.get("capped"))
                      and eligible(meta) and eligible(ga) and origin and ga.get("channel") == "google / organic"
                      and meta.get("search_type") == "web" and (analytics.get("landing") or
                      (start,end)==(ga["period_start"],ga["observed"])))
    grouped, earlier, sessions = defaultdict(list), defaultdict(list), defaultdict(list)
    scoped_ga = eligible(ga) and bool(analytics.get("landing"))
    matches = []
    for r in landings:
        if scoped_ga and not in_scope(r,ga):
            continue
        matches.append(r)
        path = r.get("url","")
        if comparable and path.startswith("/") and not path.startswith("//"):
            landing = origin.rstrip("/") + path
            if contains(meta["property"], landing):
                sessions[url_key(landing)].append(r)
    dimension = "query" if query_mode else "url"
    profile = "pairs" if page else ("queries" if query_mode else "pages")
    for r in data.get(profile, fallback):
        key = r.get(dimension)
        if not key or (page and r.get("url") != page) or term.casefold() not in key.casefold():
            continue
        if in_scope(r,meta):
            grouped[key].append(r)
        elif prior and prior >= first and prior <= r.get("date","") < start:
            earlier[key].append(r)
    identities = Counter(url_key(k) for k in {r["url"] for r in data.get(profile, fallback)
                         if r.get("url") and in_scope(r, meta)}) if not query_mode and comparable else Counter()
    ambiguous = {key for key in sessions if identities[key]>1} if not query_mode else set()
    rows = []
    for key, evidence in grouped.items():
        m = metrics(evidence)
        change = delta(evidence, earlier[key], (b-a).days+1,
                       meta.get("partial") or meta.get("capped")) if prior else None
        matched = [] if query_mode or not comparable or url_key(key) in ambiguous else sessions.get(url_key(key),[])
        rows.append(dict(name=key, **m, change=change, sessions=totals(matched,"sessions"),
                         events=totals(matched,"conversions"), evidence=evidence))
    rows.sort(key=lambda r: (r["clicks"] is None, -(r["clicks"] or 0), r["name"]))
    trend = sorted((r for r in daily if r.get("date") and in_scope(r,meta)
                    and r.get("clicks") is not None), key=lambda r:r["date"])
    return dict(visible_clicks=totals(rows,"clicks"), trend=trend, peak=max([1]+[r["clicks"] for r in trend]), rows=rows, meta=meta, ga=ga, comparable=comparable, start=start, end=end,
                ga_start=start if scoped_ga else ga.get("period_start"),
                ga_end=end if scoped_ga else ga.get("observed"),
                previous_end=(a-timedelta(days=1)).isoformat() if prior and prior >= first else "",
                previous=prior if prior >= first else "", ga_rows=matches,
                ga_total=totals(matches,"sessions"), current=metrics([r for r in daily if in_scope(r,meta)]))


def register_insights(app, history, render, detail, artifact_path, form):
    updater = app.state.owned_refresh = OwnedRefresh(history)
    jobs = app.state.owned_jobs = updater.jobs
    store = KeywordStore(history)

    def read(key, choices):
        if not key:
            return {}
        if key not in choices:
            raise HTTPException(404, "Unknown project source.")
        file = FILE if choices[key]["native"] else "dataset.json"
        run = detail(key)
        raw,_ = snapshot_bytes(run,file,artifact_path)
        payload = parse_snapshot(raw,run)
        if choices[key]["status"] == "partial":
            payload["source"]["partial"] = True
        return payload

    @app.post("/seo/insights/action")
    async def save_action(request: Request):
        f = await form(request,repeated=("board_col",),max_bytes=64000)
        project,source = f.get("project"),f.get("source")
        page,query = f.get("landing_page",""),f.get("investigate","")
        action = f.get("action","").strip()
        if not project or not source or not 1<=len(action)<=500:
            raise HTTPException(400,"Enter an action of up to 500 characters.")
        data = read(source,catalog(history,project))
        observed = report(data,{},f.get("start"),f.get("end"),page,"",True)
        case = query_case(observed,source,page,query)
        row = case["row"]
        change = row["change"] if row["change"] is not None else "unavailable"
        note = (f'{observed["meta"].get("property","")} / {observed["start"]} to {observed["end"]} / '
                f'Click change {change}')
        context = dict(start=observed["start"], end=observed["end"])
        if not history.task(project,case["rule"],page):
            matches = inspect_samples(history,project,detail,artifact_path,page,query,observed["start"],
                                      observed["end"],audit_only=True)["audits"]
            if matches:
                context["audit"] = matches[0]["run"]
        history.save_task(project,case["rule"],page,action=action,title=query,note=note,review_context=context,
                          baseline_run=source,criterion="Check the page again and compare a later search period independently.")
        params = {key:f.get(key) for key in ("ga4_source","view","q","p","sort","back_q","back_p","signal","back_signal")}
        for key in ("start","end","metric","ranking_scope","order_by","direction","q","page"):
            params["board_"+key] = f.get("board_"+key)
        return RedirectResponse(report_url(REPORT,project=project,source=source,landing_page=page,
            start=observed["start"],end=observed["end"],investigate=query,
            board_col=f.get("board_col",[]),**params)+"#investigation",303)

    @app.post("/seo/insights/sync")
    async def sync(request: Request):
        f = await form(request)
        project, service = f.get("project"), f.get("service")
        if (getattr(app.state,"practice",False) or service not in ("gsc","ga4") or not project
                or not history.google_connection(project,service)):
            raise HTTPException(400,"Connect the project first.")
        if not f.get("stop") and not f.get("retry"):
            if history.google_connection(project,service)["property_id"]!=f.get("binding"):
                raise HTTPException(409,"Connection changed. Reopen the Dashboard and check the property.")
        try:
            if f.get("stop"):
                updater.cancel(project,service,f.get("attempt"))
            else:
                updater.submit(project,service,f)
        except UpdateBusy as exc:
            raise HTTPException(409,str(exc)) from exc
        except ValueError as exc:
            raise HTTPException(400,str(exc)) from exc
        if service=="gsc" and f.get("dashboard"):
            return RedirectResponse(report_url("dashboard",project=project,google="sync"),303)
        return RedirectResponse(report_url(REPORT,project=project),303)

    @app.post("/seo/insights/refresh")
    async def refresh(request: Request):
        fields = await form(request)
        project,service = fields.get("project"),fields.get("service")
        if (getattr(app.state,"practice",False) or not project or service not in ("gsc","ga4")
                or fields.get("cadence") not in ("0","1","7")):
            raise HTTPException(400,"Choose a project, service and refresh interval.")
        try:
            updater.configure(project,service,fields.get("binding"),int(fields["cadence"]),fields.get("attempt"))
        except ValueError as exc:
            raise HTTPException(400,str(exc)) from exc
        url = (report_url("dashboard",project=project,google="connect")+"#gsc-setup"
               if fields.get("dashboard") else report_url(REPORT,project=project,settings=1)+"#google-settings")
        return RedirectResponse(url,303)

    @app.post("/seo/insights/save")
    async def save(request: Request):
        f = await form(request,repeated=("terms",),max_bytes=250000)
        project, key = f.get("project"), f.get("source")
        if not project or not key:
            raise HTTPException(400)
        data = read(key,catalog(history, project))
        refs: dict[str, str] = {}
        if f.get("start") or f.get("end") or f.get("landing_page"):
            selected = report(data, {}, f.get("start"), f.get("end"), f.get("landing_page",""),
                              f.get("q",""), True)
            profiles = [[r["evidence"][0] for r in selected["rows"]]]
        else:
            profiles = [data.get(profile, []) for profile in ("queries","pairs","rows")]
        for evidence in profiles:
            for row in evidence:
                if row.get("query") in f.get("terms",[]):
                    refs.setdefault(row["query"], f"{row.get('run',key)}:{row.get('row','')}")
        if not refs or set(refs) != set(f.get("terms", [])):
            raise HTTPException(400,"Select queries from this snapshot.")
        name = f.get("list","")
        try:
            if f.get("new_list","").strip():
                name = f["new_list"].strip()
                try:
                    store.create_list(project, name, f.get("market", ""))
                except sqlite3.IntegrityError:
                    raise HTTPException(400, "This list exists. Select it from the saved lists.") from None
            count = store.add(project,name,[(q,"") for q in refs],source_run=key,source_refs=refs)
            if f.get("campaign"):
                store.track(project,name,f["campaign"],list(refs),f.get("active_from",""))
        except ValueError as exc:
            raise HTTPException(400,str(exc)) from exc
        return RedirectResponse(report_url("saved-keywords",project=project,list=name,
                                notice=f"{count} added · {len(refs)-count} already saved"),303)

    def insights(request, project):
        if not project:
            projects = history.projects()
            if len(projects)!=1:
                return RedirectResponse("/seo/projects",303)
            project = projects[0]["name"]
        args = request.query_params
        progress = dict(jobs.get(project) or {}) or None
        if progress:
            linked = history.google_connection(project,progress["service"])
            if not linked or linked["property_id"]!=progress["binding"]:
                progress = None
        sources, ga_sources = catalog(history,project), labels(history,project)
        def select(param, service, choices):
            if param in args:
                return "" if args[param] == "off" else args[param]
            binding = history.google_connection(project, service)
            return next((key for key, item in choices.items()
                         if item["status"] == "succeeded" and
                         (not binding or binding["property_id"] == item["property"])), "")
        source = select("source", "gsc", sources)
        ga_id = select("ga4_source", "ga4", ga_sources)
        page, term = args.get("landing_page",""),args.get("q","")
        mode = bool(page or args.get("view")=="queries")
        search = read(source, sources)
        analytics = read(ga_id, ga_sources)
        status = mapping(history.targets(project), search.get("source", {}).get("property"),
                         history.google_connection(project,"gsc"))
        binding = history.google_connection(project,"ga4")
        ga_mismatch = bool(binding and ga_id and ga_sources[ga_id]["property"]!=binding["property_id"])
        if ga_mismatch or status in ("Check website and property scope", "Different from connected property"):
            analytics = dict(analytics, allow_join=False)
        view = report(search, analytics, args.get("start"),args.get("end"),page,term,mode)
        view["mapping"] = status
        signal = args.get("signal","")
        if signal not in SIGNALS or (signal=="overlap" and not page):
            raise HTTPException(400,"Choose an available search diagnostic.")
        if view["meta"] and view["start"] and view["end"]:
            annotate(view,search,page,mode)
            options = {k:v for k,v in SIGNALS.items() if k!="overlap" or page}
            view["diagnostics"] = [(k,v,sum(not k or k in r["signals"] for r in view["rows"]))
                                   for k,v in options.items()]
            if signal:
                view["rows"] = [r for r in view["rows"] if signal in r["signals"]]
                view["visible_clicks"] = totals(view["rows"],"clicks")
                if signal=="ctr" and args.get("sort","gap")=="gap":
                    view["rows"].sort(key=lambda row:-row["prior_rate_gap"])
        if args.get("sort")=="decline":
            view["rows"].sort(key=lambda r:(r["change"] is None,r["change"] or 0))
        state = dict(project=project,source=source or "off",ga4_source=ga_id or "off",start=view["start"],end=view["end"],
                     view="queries" if mode else "pages",landing_page=page,q=term,sort=args.get("sort"),
                     signal=signal,back_signal=args.get("back_signal",""),
                     back_q=args.get("back_q",""),back_p=args.get("back_p","1"))
        board = {}
        if source and args.get("board_start") and args.get("board_end"):
            board = {key:args["board_"+key] for key in
                     ("start","end","metric","ranking_scope","order_by","direction","q","page")
                     if args.get("board_"+key)}
            board["col"] = args.getlist("board_col")
            state.update({"board_"+key:value for key,value in board.items()})
        dashboard_link = report_url("dashboard", project=project, source=source,
                                    **(board or (dict(start=view["start"],end=view["end"]) if source else {})))
        def link(**kwargs):
            return report_url(REPORT, **(state|kwargs))
        if args.get("export"):
            fields = ["name","clicks","impressions","ctr","position","change"]
            if not mode:
                fields += ["sessions","events"]
            if "diagnostics" in view:
                fields.extend(EXPORT_FIELDS)
            return table_export("organic-insights",[*fields,"start","end","GSC","GA4","landing_page","previous_start","previous_end","GSC property","GA4 property","GA4 timezone","GA4 channel","unavailable_fields"],
                                ([r[k] for k in fields]+[view["start"],view["end"],source,ga_id,page,
                                 view["previous"],view["previous_end"],view["meta"].get("property"),
                                 view["ga"].get("property"),view["ga"].get("timezone"),view["ga"].get("channel"),",".join(k for k in fields if r[k] is None)]
                                 for r in view["rows"]), "csv")
        try:
            n = max(1,int(args.get("p","1")))
        except ValueError:
            raise HTTPException(400) from None
        reviews = list(saved_reviews(history.tasks(project),sources))
        if page and source:
            tasks = {r["task"]["rule"] for r in reviews if r["task"]["page_key"]==page}
            for row in view["rows"][(n-1)*25:n*25]:
                row["tracked_action"] = review_key(view,source,page,row["name"]) in tasks
        investigation = None
        if args.get("investigate"):
            query = args["investigate"]
            investigation = query_case(view,source,page,query)
            investigation.update(inspect_samples(history,project,detail,artifact_path,page,query,
                                                view["start"],view["end"]))
            investigation["task"] = history.task(project,investigation["rule"],page)
            task = investigation["task"]
            if task:
                investigation["crawl_check"] = subsequent_audit(history,project,task,detail,artifact_path)
                selected = args.get("compare_source","")
                if selected:
                    investigation["later"] = later_search(investigation,view,read(selected,sources))
                    investigation["compare_source"] = selected
        if args.get("handoff"):
            if not investigation or not investigation["task"]:
                raise HTTPException(404,"Open a saved action for this page, query and period.")
            saved = investigation["task"]
            evidence = investigation["row"]
            later = investigation.get("later",{})
            return table_export("search-action",
                ["Project","GSC property","Snapshot","Page","Query","From","To","Clicks","Impressions",
                 "Previous from","Previous to","Click change","Action","Updated","Follow-up criterion",
                 "Later snapshot","Later from","Later to","Later clicks","Later change","Comparison unavailable"],
                [[project,view["meta"].get("property"),source,page,investigation["query"],view["start"],view["end"],
                  evidence["clicks"],evidence["impressions"],view["previous"],view["previous_end"],evidence["change"],
                  saved["action"],saved["updated_at"],saved["criterion"],investigation.get("compare_source"),
                  later.get("start"),later.get("end"),later.get("current"),later.get("change"),
                  later.get("reason") if later else "No later snapshot selected"]])
        job = app.state.google_jobs.get(args.get("connect"))
        last = reporting_end()
        return render("seo_report", report=REPORT,title="Organic Traffic Insights",project=project,
                      selected={"name":project},connections={k:history.google_connection(project,k) for k in ("gsc","ga4")},
                      auth=job if job and job["project"]==project else None, sync=progress,
                      updates={k:updater.status(project,k) for k in ("gsc","ga4")},
                      error=args.get("error"),first_day=last-timedelta(days=55),last_day=last,
                      show_connections=args.get("settings"),ga_mismatch=ga_mismatch,reviews=reviews,investigation=investigation,dashboard_link=dashboard_link,sources=sources,ga_sources=ga_sources,state=state,mode=mode,link=link,n=n,
                      lists=store.lists(project),campaigns=store.campaigns(project),**view)
    return insights
