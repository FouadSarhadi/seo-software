"""Studio source bindings, historical snapshots and Organic Traffic Insights."""
from collections import Counter, defaultdict
from datetime import date, timedelta
import json
from threading import Thread, Lock

from fastapi import HTTPException, Request
from fastapi.responses import RedirectResponse

from seo_analysis.core import tools
from seo_analysis.core.urls import url_key
from seo_analysis.research.performance import metrics
from seo_analysis.storage.keyword_store import KeywordStore
from seo_analysis.ui.dashboard import FILE, catalog
from seo_analysis.ui.keyword_routes import table_export
from seo_analysis.ui.owned_sync import collect, ANALYTICS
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
    comparable = bool(eligible(meta) and eligible(ga) and origin and ga.get("channel") == "google / organic"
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
            sessions[url_key(origin+path)].append(r)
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
    identities = Counter(url_key(k) for k in grouped) if not query_mode else {}
    ambiguous = {key for key in sessions if identities[key]>1} if not query_mode else set()
    rows = []
    for key, evidence in grouped.items():
        m = metrics(evidence)
        old = totals(earlier[key],"clicks")
        delta = m["clicks"]-old if None not in (old,m["clicks"]) else None
        matched = [] if query_mode or not comparable or url_key(key) in ambiguous else sessions.get(url_key(key),[])
        rows.append(dict(name=key, **m, change=delta, sessions=totals(matched,"sessions"),
                         events=totals(matched,"conversions"), evidence=evidence))
    rows.sort(key=lambda r: (r["clicks"] is None, -(r["clicks"] or 0), r["name"]))
    trend = sorted((r for r in daily if r.get("date") and in_scope(r,meta)
                    and r.get("clicks") is not None), key=lambda r:r["date"])
    return dict(trend=trend, peak=max([1]+[r["clicks"] for r in trend]), rows=rows, meta=meta, ga=ga, comparable=comparable, start=start, end=end,
                ga_start=start if scoped_ga else ga.get("period_start"),
                ga_end=end if scoped_ga else ga.get("observed"),
                previous_end=(a-timedelta(days=1)).isoformat() if prior and prior >= first else "",
                previous=prior if prior >= first else "", ga_rows=matches,
                ga_total=totals(matches,"sessions"), current=metrics([r for r in daily if in_scope(r,meta)]))


def register_insights(app, history, render, detail, artifact_path, form):
    jobs = {}
    guard = Lock()
    store = KeywordStore(history)

    def read(key, choices):
        if not key:
            return {}
        if key not in choices:
            raise HTTPException(404, "Unknown project source.")
        file = FILE if choices[key]["native"] else "dataset.json"
        return json.loads(artifact_path(detail(key), file).read_text("utf8"))

    @app.post("/seo/insights/sync")
    async def sync(request: Request):
        f = await form(request)
        project, service = f.get("project"), f.get("service")
        if service not in ("gsc","ga4") or not project or not history.google_connection(project, service):
            raise HTTPException(400, "Connect the project first.")
        with guard:
            if f.get("stop"):
                if project in jobs:
                    jobs[project]["stop"] = True
            elif jobs.get(project,{}).get("state") != "running":
                job = jobs[project] = dict(service=service, state="running", completed=0, reused=0)
                def work():
                    try:
                        result = collect(history,project,service,f,job)
                        job.update(state="ready", result=result)
                    except (ValueError,RuntimeError,OSError) as exc:
                        job.update(state="failed", message=str(exc))
                    except Exception:
                        job.update(state="failed", message="Collection interrupted. Retry to resume.")
                Thread(target=work,daemon=True).start()
        return RedirectResponse(report_url(REPORT,project=project),303)

    @app.post("/seo/insights/save")
    async def save(request: Request):
        f = await form(request,repeated=("terms",),max_bytes=250000)
        project, key = f.get("project"), f.get("source")
        if not project or not key:
            raise HTTPException(400)
        data = read(key,catalog(history, project))
        refs = {}
        for profile in ("queries","pairs","rows"):
            for row in data.get(profile,[]):
                if row.get("query") in f.get("terms",[]):
                    refs.setdefault(row["query"], f"{row.get('run',key)}:{row.get('row','')}")
        if not refs:
            raise HTTPException(400,"Select queries from this snapshot.")
        name = f.get("list","")
        try:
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
        view = report(read(source,sources),read(ga_id,ga_sources),args.get("start"),args.get("end"),page,term,mode)
        if args.get("sort")=="decline":
            view["rows"].sort(key=lambda r:(r["change"] is None,r["change"] or 0))
        state = dict(project=project,source=source or "off",ga4_source=ga_id or "off",start=view["start"],end=view["end"],
                     view="queries" if mode else "pages",landing_page=page,q=term,sort=args.get("sort"),
                     back_q=args.get("back_q",""),back_p=args.get("back_p","1"))
        def link(**kwargs):
            return report_url(REPORT, **(state|kwargs))
        if args.get("export"):
            fields = ["name","clicks","impressions","ctr","position","change"]
            if not mode:
                fields += ["sessions","events"]
            return table_export("organic-insights",[*fields,"start","end","GSC","GA4","landing_page","previous_start","previous_end","unavailable_fields"],
                                ([r[k] for k in fields]+[view["start"],view["end"],source,ga_id,page,
                                 view["previous"],view["previous_end"],",".join(k for k in fields if r[k] is None)]
                                 for r in view["rows"]), "csv")
        try:
            n = max(1,int(args.get("p","1")))
        except ValueError:
            raise HTTPException(400) from None
        job = app.state.google_jobs.get(args.get("connect"))
        last = date.today()-timedelta(days=4)
        return render("seo_report", report=REPORT,title="Organic Traffic Insights",project=project,
                      selected={"name":project},connections={k:history.google_connection(project,k) for k in ("gsc","ga4")},
                      auth=job if job and job["project"]==project else None, sync=jobs.get(project),
                      error=args.get("error"),first_day=last-timedelta(days=55),last_day=last,
                      sources=sources,ga_sources=ga_sources,state=state,mode=mode,link=link,n=n,
                      lists=store.lists(project),campaigns=store.campaigns(project),**view)
    return insights
