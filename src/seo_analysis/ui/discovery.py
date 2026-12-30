"""Project-scoped, offline discovery and catalog imports."""
from collections import defaultdict
import csv
from datetime import date, datetime, timezone
from secrets import token_hex
from time import monotonic
from seo_analysis.research.observation_bundle import BUNDLE_FILE, BUNDLE_TOOL, ObservationBundle, payload_digest
from seo_analysis.research.local_capture import extract, reviewed
from seo_analysis.research.regional import extend_search, history_options
from seo_analysis.ui.regional import for_seed
from hashlib import sha256
import json

from fastapi import HTTPException, Request
from fastapi.responses import RedirectResponse
from starlette.concurrency import run_in_threadpool
from starlette.datastructures import UploadFile

from seo_analysis.ui.dashboard import catalog, FILE as PERFORMANCE, snapshot_bytes, parse_snapshot
from seo_analysis.research.owned_keywords import build_catalog, TOOL as OWNED_KEYWORDS
from seo_analysis.research.owned import mapping
from seo_analysis.ui.keyword_routes import keyword_catalogs
from seo_analysis.research.performance import metrics
from seo_analysis.research.discovery import parse, replay, SURFACES
from seo_analysis.storage.keyword_store import KeywordStore, market, text
from seo_analysis.ui.keyword_routes import table_export, DISCOVERY
from seo_analysis.ui.seo_reports import report_url, publish, save_bundle
from seo_analysis.ui.uploads import export_form, export_input, import_upload

REPORT = "search-discovery"
TOOL = "studio.discovery"
FILE = "discovery.json"


def register_discovery(app, history, render, detail, artifact, verify, form):
    from seo_analysis.ui.magic_sources import register_sources
    register_sources(app, history, detail, artifact, form, publish, report_url)
    store = KeywordStore(history)
    scratch = {}

    # Keep only parsed candidates in memory. Preview tickets are scoped to a project.
    previews, parsed = {}, {}

    @app.post("/seo/discovery/preview")
    async def preview(request: Request):
        async with export_form(request, max_files=10) as f:
            verify(f.get("token"))
            project = f.get("project","")
            if not project or project not in {p["name"] for p in history.projects()}:
                raise HTTPException(404)
            baseline = f.get("baseline","")
            defaults = {}
            if baseline:
                if not any(r["id"]==baseline and r["tool"]==TOOL and r["status"]=="succeeded"
                           for r in history.list_runs(project,archived=False)):
                    raise HTTPException(404,"Choose a session in this project.")
                previous = json.loads(artifact(detail(baseline),FILE).read_text("utf8"))
                if "review" not in previous:
                    raise HTTPException(400,"Start with a reviewed Google session.")
                defaults = dict(previous["source"],depth=previous["requested_depth"],
                                target=previous["source"].get("target",""))
                if not defaults["target"]:
                    defaults["target"] = detail(previous["dataset"])["manifest"]["parameters"]["target"]
            else:
                defaults = {k:f.get(k,"") for k in ("market","device","language","target")}
            pages, hits = [], 0
            started = monotonic()
            for file in f.getlist("pages"):
                if not isinstance(file, UploadFile) or not file.filename:
                    continue
                raw = await file.read()
                cache_key = (project, sha256(raw).hexdigest())
                if cache_key in parsed and not f.get("force"):
                    hits += 1
                else:
                    try:
                        candidate = await run_in_threadpool(extract,raw)
                    except (ValueError, RecursionError) as exc:
                        raise HTTPException(400,"Unreadable Google results. Use UTF-8 HTML or manual entry.") from exc
                    if len(parsed)>=30:
                        parsed.pop(next(iter(parsed)))
                    parsed[cache_key] = candidate
                pages.append(parsed[cache_key])
            if not pages:
                pages = [dict(query=str(f.get("phrase",""))[:256],urls=[],related=[],digest="",truncated=False)]
            ticket = token_hex(16)
            if len(previews)>=10:
                previews.pop(next(iter(previews)))
            previews[ticket] = (project,pages,baseline)
            baselines = {r["id"]:detail(r["id"])["manifest"]["parameters"]
                         for r in history.list_runs(project,archived=False) if r["tool"]==TOOL}
            return render("seo_report",baselines=baselines,report=REPORT,title="Search Discovery",project=project,
                          selected={"name":project},defaults=defaults,baseline=baseline,preview=pages,ticket=ticket,hits=hits,
                          elapsed=round((monotonic()-started)*1000))

    @app.post("/seo/discovery/collect")
    async def collect(request: Request):
        fields = await form(request,max_bytes=5000000)
        project = fields.get("project","")
        owner, pages, pinned = previews.get(fields.get("ticket"),(None,None,None))
        if not project or owner!=project or project not in {p["name"] for p in history.projects()}:
            raise HTTPException(404,"Unknown or expired preview.")
        try:
            bundle,data = reviewed(fields,pages,datetime.now(timezone.utc))
            baseline = fields.get("baseline")
            if pinned and pinned != baseline:
                raise ValueError("This follow-up belongs to another session. Review the capture again.")
            prev = None
            if baseline:
                active = {r["id"]:r["tool"] for r in history.list_runs(project,archived=False)}
                if active.get(baseline)!=TOOL:
                    raise HTTPException(404)
                prev = json.loads(artifact(detail(baseline),FILE).read_text("utf8"))
                if "review" not in prev or active.get(prev.get("dataset"))!=BUNDLE_TOOL:
                    raise HTTPException(404)
                old = ObservationBundle.model_validate_json(
                    artifact(detail(prev["dataset"]),BUNDLE_FILE).read_bytes())
                if (old.target!=bundle.target or prev.get("requested_depth")!=data["requested_depth"]
                        or any(prev["source"].get(k)!=data["source"][k]
                               for k in ("engine","market","device","language","location"))
                        or max(c.observed_at for c in old.captures)>=bundle.captures[0].observed_at):
                    raise ValueError("Choose an earlier session with matching target, depth and locale.")
                combined = old.captures + [c.model_copy(update={"id":f"q{n}"})
                    for n,c in enumerate(bundle.captures,len(old.captures)+1)]
                run = sha256((baseline+bundle.source_run_id).encode()).hexdigest()
                bundle = ObservationBundle.model_validate(dict(bundle.model_dump(),captures=combined,
                    captures_sha256=payload_digest(combined),source_run_id=run))
                data["baseline"] = baseline
            for note,capture in zip(data["review"],bundle.captures[-len(pages):],strict=True):
                note["capture"] = capture.id
            data["source"]["target"] = bundle.target
            extend_search(data,prev)
            data["dataset"] = await run_in_threadpool(save_bundle,history,project,bundle)
            identity = sha256(json.dumps([TOOL,project,data]).encode()).hexdigest()
            rid = await run_in_threadpool(publish,history,project,identity,TOOL,FILE,data,
                                          data["source"],{"rows":len(data["rows"])})
        except (ValueError,OverflowError) as exc:
            raise HTTPException(400,str(exc)[:500]) from exc
        return RedirectResponse(report_url(REPORT,project=project,source=rid,mode="auto" if baseline else ""),303)

    @app.post("/seo/discovery/topics")
    async def topic_lookup(request: Request):
        from seo_analysis.research.topic_sources import topics
        fields = await form(request)
        if fields.get("project") not in {p["name"] for p in history.projects()}:
            raise HTTPException(404)
        try:
            return await run_in_threadpool(topics,fields.get("seed","").strip(),fields.get("language",""))
        except ValueError as exc:
            raise HTTPException(400,str(exc)) from exc

    @app.post("/seo/discovery/owned")
    async def from_owned(request: Request):
        fields = await form(request)
        project = fields.get("project","")
        rid = fields.get("source","")
        supplement_id = fields.get("supplement","")
        overlay = bool(supplement_id and fields.get("attach")=="1")

        def prepare():
            if not project or project not in {p["name"] for p in history.projects()}:
                raise HTTPException(404,"Unknown project.")
            choice = catalog(history,project).get(rid)
            if not choice or not choice["native"] or choice["status"]!="succeeded":
                raise HTTPException(404,"Choose a complete Search Console snapshot in this project.")
            run = detail(rid)
            raw, digest = snapshot_bytes(run,PERFORMANCE,artifact)
            data = parse_snapshot(raw,run)
            prop = data["source"].get("property")
            if mapping(history.targets(project),prop,history.google_connection(project,"gsc"))!="Matches project website":
                raise HTTPException(409,"Choose a snapshot matching the project website and connected property.")
            extra = None
            if supplement_id:
                runs = history.list_runs(project,archived=False)
                if not any(c["id"]==supplement_id and not c["owned"]
                           for c in keyword_catalogs(runs,detail,artifact)):
                    raise HTTPException(404,"Choose an original catalog from this project.")
                if not overlay:
                    extra = json.loads(artifact(detail(supplement_id),"dataset.json").read_text("utf8"))
            try:
                result = build_catalog(data,rid,int(fields.get("span","28")),extra,"" if overlay else supplement_id)
            except ValueError as exc:
                raise HTTPException(400,str(exc)) from exc
            identity = sha256(json.dumps([OWNED_KEYWORDS,project,digest,result],sort_keys=True).encode()).hexdigest()
            return publish(history,project,identity,OWNED_KEYWORDS,"dataset.json",result,
                           result["source"],{"rows":len(result["rows"])})

        saved = await run_in_threadpool(prepare)
        if overlay:
            return RedirectResponse(report_url("keyword-magic-tool",project=project,catalog=supplement_id,
                                               site=saved,seed=fields.get("seed","")[:512]),303)
        return RedirectResponse(report_url("keyword-magic-tool",project=project,catalog=saved,
                                           seed=fields.get("seed","")[:512]),303)

    @app.post("/seo/discovery/catalog")
    async def from_capture(request: Request):
        from io import BytesIO, StringIO
        from seo_analysis.research.imports import ExportInput

        fields = await form(request)
        project, rid = fields.get("project",""), fields.get("source","")
        if project not in {p["name"] for p in history.projects()} or not any(r["id"] == rid and r["tool"] == TOOL and r["status"] == "succeeded"
                                  for r in history.list_runs(project, archived=False)):
            raise HTTPException(404, "Choose a saved search from this project.")
        data = json.loads(artifact(detail(rid), FILE).read_text("utf8"))
        src = data["source"]
        try:
            seed = text(fields.get("seed",""), "seed", 256)
            # Use the traversal's loop and duplicate handling. Don't invent volume for suggestions.
            result = replay(data["rows"], seed, mode="auto", surface="all",
                            depth=3, goal=100, budget=50, fold_parents=True)
            terms = list(dict.fromkeys(i["term"] for i in result["ideas"] if i["counted"]))
            if not terms:
                return RedirectResponse(report_url(REPORT, project=project, source=rid, seed=seed, surface="all", mode="auto", empty_search=1),303)
            output = StringIO()
            writer = csv.writer(output)
            writer.writerow(["Keyword"])
            writer.writerows([term] for term in terms)
            raw = output.getvalue().encode("utf-8-sig")
            file = UploadFile(BytesIO(raw), filename="suggestions.csv", size=len(raw))
            meta = ExportInput("", "keywords", f"Search Discovery - {seed}", src["observed"],
                               locale=f"{src['language']}-{src['market']}", device=src["device"],
                               discovery_run=rid, discovery_seed=seed)
            saved = await run_in_threadpool(import_upload, history.workspace, file, meta, project=project)
            if "dataset.json" not in saved.artifacts:
                raise ValueError(next(iter(saved.warnings),"No keywords to import."))
        except ValueError as exc:
            raise HTTPException(400,str(exc)) from exc
        return RedirectResponse(report_url("keyword-magic-tool", project=project, catalog=saved.run_id,
                               region=src["market"],language=src["language"],device=src["device"]),303)

    @app.post("/seo/discovery/import")
    async def upload(request: Request):
        async with export_form(request) as f:
            verify(f.get("token"))
            project, file = f.get("project",""), f.get("file")
            if project and project not in {p["name"] for p in history.projects()}:
                raise HTTPException(404)
            if not isinstance(file, UploadFile):
                raise HTTPException(400,"Choose a file.")
            try:
                dest = f.get("report")
                if dest in DISCOVERY | {"keyword-overview"} and project:
                    result = await run_in_threadpool(import_upload, history.workspace, file,
                                                     export_input(f,"keywords"), project=project)
                    if "dataset.json" not in result.artifacts:
                        raise ValueError(next(iter(result.warnings),"Import failed."))
                    return RedirectResponse(report_url(dest, project=project, catalog=result.run_id,
                                            tab="bulk" if dest=="keyword-overview" else ""),303)
                source = dict(market=market(f.get("market","")), observed=date.fromisoformat(f.get("observed","")).isoformat(),
                              engine=text(f.get("engine",""),"engine"), language=text(f.get("language",""),"language"),
                              device=text(f.get("device",""),"device"))
                rows = parse((await file.read()).decode("utf-8-sig"))
                data = dict(source=source, rows=rows)
                identity = sha256(json.dumps([TOOL,project,data]).encode()).hexdigest()
                if project:
                    rid = await run_in_threadpool(publish,history,project,identity,TOOL,FILE,data,source,{"rows":len(rows)})
                else:
                    if len(scratch) >= 5:
                        scratch.pop(next(iter(scratch)))
                    rid = identity
                    scratch[rid] = data
            except (ValueError,csv.Error) as exc:
                raise HTTPException(400,str(exc)) from exc
        return RedirectResponse(report_url(REPORT, project=project, source=rid, seed=f.get("seed") or rows[0]["parent"]),303)

    @app.api_route("/seo/search-discovery", methods=["GET","POST"])
    async def explore(request: Request):
        post = request.method == "POST"
        args = await form(request,repeated=("keep","prune","expand","pick"),max_bytes=500000) if post else request.query_params
        project = args.get("project","")
        if project and project not in {p["name"] for p in history.projects()}:
            raise HTTPException(404)
        sources = ({r["id"]:detail(r["id"])["manifest"]["parameters"]
                    for r in history.list_runs(project,archived=False) if r["tool"]==TOOL}
                   if project else {k:v["source"] for k,v in scratch.items()})
        saved = {r["id"]:detail(r["id"])["manifest"]["parameters"]
                 for r in history.list_runs(project,archived=False) if r["tool"]=="studio.exploration"} if project else {}
        revision = args.get("revision")
        if revision:
            if revision not in saved:
                raise HTTPException(404)
            frozen = json.loads(artifact(detail(revision),"scope.json").read_text("utf8"))
            if not post:
                args = frozen
            elif (args.get("source"),args.get("seed")) != (frozen["source"],frozen["seed"]):
                raise HTTPException(400,"Exploration scope changed.")
        rid = "" if not post and not revision and args.get("intake") else args.get("source",next(iter(sources),""))
        if rid and rid not in sources:
            raise HTTPException(404)
        prefs = history.search_defaults(project) if project else {}
        region = args.get("market") or prefs.get("market","")
        language = args.get("language") or prefs.get("language","")
        device = args.get("device","")
        matching = history_options(sources,region,language,device)
        if project and args.get("seed"):
            matching = await run_in_threadpool(for_seed,matching,args["seed"],detail,artifact)
        if project and not post and not revision and not args.get("intake") and "source" not in args:
            rid = next(iter(matching),"")
        ctx = dict(report=REPORT, title="Search Discovery", project=project, selected={"name":project},
                   saved=saved, sources=sources, rid=rid, empty_search=args.get("empty_search"),
                   intake_target=args.get("target","")[:256],
                   intake_market=region or "IR",intake_language=language,intake_device=device,
                   matching=matching,history_rows=history_options(sources),
                   seed=args.get("seed",""), surfaces=SURFACES)
        if rid:
            data = json.loads(artifact(detail(rid),FILE).read_text("utf8")) if project else scratch[rid]
            source = data["source"]
            ctx.update(collection=data if "review" in data else None)
            if data.get("baseline") in sources:
                ctx["earlier"] = data["baseline"]
            seed = args.get("seed") or source.get("root") or data["rows"][0]["parent"]
            lists = [l for l in store.lists(project) if l["market"]==source["market"]] if project else []
            choices = {k:set(args.get(k,[])) if post or revision else set() for k in ("keep","prune","expand")}
            if args.get("reset"):
                choices = {key: set() for key in choices}
            try:
                scope = dict(relevance=args.get("relevance",frozen.get("relevance","broad") if revision else "broad"),
                             surface=args.get("surface","related"),mode=args.get("mode","guided"),
                             include=args.get("include",""),exclude=args.get("exclude",""),
                             depth=int(args.get("depth",3)), goal=int(args.get("goal",30)), budget=int(args.get("budget",16)))
                existing = [m["term"] for l in lists for m in store.members(project,l["name"])]
                if revision:
                    existing = frozen["existing"]
                gsc = args.get("gsc","")
                choices_gsc = catalog(history, project) if project else {}
                if gsc and gsc not in choices_gsc:
                    raise HTTPException(404,"Unknown Search Console snapshot.")
                scope["fold_parents"] = frozen.get("fold_parents",False) if revision else True
                result = replay(data["rows"], seed, existing=existing, **scope, **choices)
                if post and project and args.get("op") == "bookmark":
                    state = dict(scope, project=project, source=rid, seed=seed, existing=existing,
                                 gsc=gsc, view=args.get("view","All"), **{k:sorted(v) for k,v in choices.items()})
                    identity = sha256(json.dumps(["studio.exploration",state],sort_keys=True).encode()).hexdigest()
                    version = await run_in_threadpool(publish,history,project,identity,"studio.exploration",
                                                      "scope.json",state,{"seed":seed,"source":rid},{})
                    return RedirectResponse(report_url(REPORT,project=project,revision=version),303)
                ideas = result["ideas"]
                ctx.update(gsc=gsc, choices_gsc=choices_gsc)
                if gsc:
                    filename = PERFORMANCE if choices_gsc[gsc]["native"] else "dataset.json"
                    sample = json.loads(artifact(detail(gsc),filename).read_text("utf8"))
                    terms, pages = defaultdict(list), defaultdict(set)
                    for r in sample.get("queries",sample.get("rows",[])):
                        terms[r.get("query")].append(r)
                    for r in sample.get("pairs",[]):
                        pages[r.get("query")].add(r["url"])
                    ctx.update(gsc_meta=sample["source"])
                    for i in ideas:
                        i.update(measures=metrics(terms[i["term"]]), pages=sorted(pages[i["term"]]))
                view = args.get("view","All")
                shown = [i for i in ideas if view=="All" or i["status"]==view]
                op = args.get("op") if post else ""
                picked = [i for i in shown if i["row"] in args.get("pick",[])]
                if op in ("export","selected","pending"):
                    output = picked if op=="selected" else shown
                    if op=="pending":
                        output = [i for i in shown if i["coverage"]=="uncollected" and i["counted"]]
                    return table_export("discovery", ["Seed","Keyword","Decision","Reason","Depth","Next block",
                                        "Parent","Observed phrase","Surface","Row","Run","Block observed",*source.keys()],
                                        ([seed,i["term"],i["status"],i["why"],i["level"],i["coverage"],
                                          r["parent"],r["child"],r["surface"],r["row"],rid,r.get("captured",source.get("observed")),*source.values()]
                                         for i in output for r in i["parents"]))
                if op=="brief" and project:
                    if not picked or len(picked)>250:
                        raise ValueError("Select 1-250 terms.")
                    for i in picked:
                        history.collect_brief_item(project,i["term"],source_run=rid,row_ref=i["row"])
                    ctx.update(notice="Selected terms added to the project brief.")
                if op=="save":
                    if not project or not picked or len(picked)>250:
                        raise ValueError("Select 1-250 terms and a project list.")
                    refs = {i["term"]: ",".join(str(r["row"]) for r in i["parents"]) for i in picked}
                    count = store.add(project,args.get("list",""),[(t,"") for t in refs],source_run=rid,
                                      source_refs=refs,location=source["market"])
                    ctx.update(saved_list=args["list"],notice=f"{count} added, {len(refs)-count} already saved.")
            except ValueError as exc:
                raise HTTPException(400,str(exc)) from exc
            ctx.update(result, revision=revision, seed=seed, choices=choices, source=source, scope=scope, lists=lists,
                       shown=shown, decision_filter=view, visible_ids={str(r["row"]) for i in shown for r,_,_ in i["edges"]})
        return render("seo_report", **ctx)
