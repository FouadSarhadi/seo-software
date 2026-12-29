"""Sherlock's offline AI evidence, volatility and ranking readers."""
from datetime import date
from hashlib import sha256
import json

from fastapi import HTTPException, Request
from fastapi.responses import RedirectResponse
from starlette.concurrency import run_in_threadpool
from starlette.datastructures import UploadFile

from seo_analysis.research.observation_bundle import BUNDLE_TOOL
from seo_analysis.research.panels import (AI_FILE, AI_TOOL, FORMULA, answers_model,
                                         panel_model, parse_answers, scopes_for)
from seo_analysis.storage.exports import Exports
from seo_analysis.ui.competitive import REPORTS, competitive
from seo_analysis.ui.keyword_routes import table_export
from seo_analysis.ui.uploads import export_form

AI = "sources-overview"
RANK = "semrush-rank"
SENSOR = "sensor"
PANELS = {AI:"AI Sources Overview", RANK:"Domain Rank", SENSOR:"Sensor", "seoquake":"SEOquake"}
KEYS = {AI:("dataset","brands","platform","model","language","start","end","q","site","prompt","uncited"),
        RANK:("dataset","scope","day","q","order","host","start","end","category","terms","threshold"),
        SENSOR:("dataset","scope","day","q","start","end","category","terms","threshold")}


def register_panels(app,history,detail,artifact,load_bundle,form,verify,link,publish,render):
    def sources(project,report):
        tool = AI_TOOL if report==AI else BUNDLE_TOOL
        return [r for r in history.list_runs(project,archived=False) if r["tool"]==tool and r["status"]=="succeeded"]

    def model(project,report,args):
        if report not in KEYS or not project:
            raise HTTPException(404)
        options = sources(project,report)
        rid = args.get("dataset") or (options[0]["id"] if options else "")
        if not rid:
            return dict(options_runs=[])
        if rid not in {r["id"] for r in options}:
            raise HTTPException(404,"Unknown project snapshot.")
        state = {k:args.get(k,"") for k in KEYS[report]}
        state["dataset"] = rid
        result = dict(state=state,options_runs=options)
        if report==AI:
            for k in ("start","end"):
                if state[k]:
                    date.fromisoformat(state[k])
            if state["end"] and state["start"]>state["end"]:
                raise ValueError("Choose dates in order.")
            if state["uncited"] not in ("","1"):
                raise ValueError("Invalid citation filter.")
            rows = json.loads(artifact(detail(rid),AI_FILE).read_text("utf8"))
            result.update(answers_model(rows,state))
        else:
            bundle = load_bundle(project,rid)
            groups,scopes,excluded = scopes_for(bundle)
            result.update(scopes=scopes,excluded=excluded,collector=bundle.collector)
            if not scopes:
                return result
            key = state["scope"] or max(scopes,key=lambda k:(len(groups[scopes[k]]),scopes[k][-1]))
            if key not in scopes:
                raise HTTPException(404,"Unknown search scope.")
            scope = scopes[key]
            result.update(panel_model(groups[scope],state),measurement=scope)
            result["fingerprint"] = sha256((rid+key+result["fingerprint"]).encode()).hexdigest()[:12]
            state.update(scope=key,day=result["day"])
            result["details"] = next((r for r in result["ranking"] if r["host"]==state.get("host")),None)
        return result

    def competition(project,report,args,download=False):
        runs = history.list_runs(project,archived=False)
        context = dict(project=project,report=report,datasets=sources(project,report))
        params = {k:args[k] for k in ("dataset","scope","day","target","rivals","mode","segment",
                                      "q","order","section","topic","inspect","baseline","movement","band","cohort","peer","links","answers","brand",
                                      "granularity","grouping","host_contains","peer_order","min_shared","min_overlap",
                                      "aliases","branding","match1","match2","match3","match4","metrics","min_demand","intent",
                                      "period","page_url","evidence_day","change_filter","channel","interval","from_day","to_day") if args.get(k)}
        if not all(params.get(k) for k in ("dataset","scope","day","target")):
            raise ValueError("Apply the report scope first.")
        if download:
            params["download"] = "1"
        result = competitive(params,context,lambda _,**ctx:ctx,history,load_bundle,detail,artifact,runs,link)
        if isinstance(result,dict):
            if download or not result.get("targets"):
                raise ValueError("Invalid competitive scope.")
            return params
        return result

    def export(project,report,args):
        if report in REPORTS:
            return competition(project,report,args,True)
        if not args.get("dataset"):
            raise HTTPException(400,"Pin a source first.")
        data = model(project,report,args)
        state = data["state"]
        if report==AI:
            if args.get("paired")=="1":
                return table_export("prompt-comparisons",
                    ["Source","Platform","Model","Language","Prompt","First UTC","Last UTC","Day UTC",
                     "Day answers","ID","Observed","Brand definitions","Mentions","Cited domains","Cited URLs"],
                    ([state["dataset"],*group["key"],group["snapshots"][0]["day"],group["snapshots"][1]["day"],
                      snap["day"],snap["n"],r["id"],r["observed_at"],state["brands"],
                      json.dumps(r["mentions"],ensure_ascii=False),json.dumps(sorted(r["sites"]),ensure_ascii=False),
                      json.dumps(r["citations"],ensure_ascii=False)]
                     for group in data["comparisons"] for snap in group["snapshots"] for r in snap["records"]))
            return table_export("answer-evidence",["Source","Denominator","ID","Platform","Model","Language",
                                "Observed","Prompt","Answer","Mentioned brands","Citations","Brand definitions","Uncited"],
                                ([state["dataset"],data["total"],r["id"],r["platform"],r["model"],r["language"],
                                  r["observed_at"],r["prompt"],r["answer"],json.dumps(r["mentions"],ensure_ascii=False),
                                  json.dumps(r["citations"],ensure_ascii=False),state["brands"],not r["citations"]] for r in data["answers"]))
        if not data.get("scopes"):
            raise HTTPException(400,"No comparable panel.")
        header = ["Corpus","Formula","Panel","Queries","Engine","Market","Language","Device","Depth","Date UTC"]
        prefix = [state["dataset"],FORMULA,data["fingerprint"],len(data["panel"]),*data["measurement"],data["day"]]
        header.extend(["Category","From UTC","To UTC","Eligible","Excluded","Compared with"])
        prefix.extend([state["category"],data["dates"][0],data["dates"][-1],data["eligible"],len(data["omitted"]),data["previous"]])
        if report==RANK:
            return table_export("domain-rank",header+["Domain","Place","Score","Move","Query","Rank","URL","Capture","Previous place","Previous points","Previous position"],
                                (prefix+[r["host"],r["place"],r["score"],r["move"],term,*hit,r["old_place"],r["old_score"],r["old_hits"].get(term,(None,))[0]]
                                 for r in data["ranking"] if not state["host"] or r["host"]==state["host"]
                                 for term,hit in r["hits"].items()))
        reading = data["reading"]
        header.extend(["Interval days","Panel turnover percent","Prior seven median","Deviation pp","Matched queries","Panel matched percent"])
        prefix.extend([reading[k] for k in ("gap","value","baseline","delta","matched_queries","matched")])
        return table_export("sensor",header+["Previous","Query","Turnover percent","Measured slots","Changed slots","Capture","Previous capture","Replacements","Newly observed","No longer observed","Threshold","Alert","Shared slots","Matched turnover percent"],
                            (prefix+[data["previous"],r["term"],r["score"],r["slots"],json.dumps(r["changed"],ensure_ascii=False),
                                     r["capture"],r["prior_capture"],r["replaced"],r["entered"],r["missing"],
                                     data["limit"],data["day"] in data["alert_days"],r["shared"],r["matched"]] for r in data["changes"]))

    jobs = app.state.exports = Exports(history,lambda p,r,a:export(p,r,a).body)

    @app.post("/seo/panels/answers")
    async def upload(request: Request):
        async with export_form(request) as f:
            verify(f.get("token"))
            project,file = f.get("project"),f.get("file")
            if project not in {p["name"] for p in history.projects()} or not isinstance(file,UploadFile):
                raise HTTPException(400)
            raw = await file.read(5000001)
            if len(raw)>5000000:
                raise HTTPException(413)
            try:
                rows = parse_answers(raw)
                identity = sha256(json.dumps([AI_TOOL,project,rows]).encode()).hexdigest()
                rid = await run_in_threadpool(publish,history,project,identity,AI_TOOL,AI_FILE,rows,{},{"answers":len(rows)})
            except (ValueError,RecursionError) as exc:
                raise HTTPException(400,"Invalid answer file. Check required fields, unique IDs, timestamps and citation URLs.") from exc
        return RedirectResponse(link(AI,project=project,dataset=rid),303)

    @app.post("/seo/panels/view")
    async def saved(request: Request):
        f = await form(request,max_bytes=64000)
        project,report = f.get("project"),f.get("report")
        if not project or report not in (*KEYS,*REPORTS):
            raise HTTPException(404)
        if f.get("remove"):
            jobs.remove(project,report,f["remove"])
            return RedirectResponse(link(report,project=project),303)
        try:
            if report in REPORTS:
                state = await run_in_threadpool(competition,project,report,f)
            else:
                state = (await run_in_threadpool(model,project,report,f)).get("state")
            if not state or (report!=AI and not state.get("scope")):
                raise ValueError("No compatible snapshot.")
            jobs.save(project,report,f.get("name",""),state,int(f.get("days",0)))
        except ValueError as exc:
            raise HTTPException(400,str(exc)) from exc
        return RedirectResponse(link(report,project=project,**state),303)

    def view(request,ctx):
        project,report = ctx["project"],ctx["report"]
        args = request.query_params
        ctx.update(title=PANELS[report],release_report=True,formula=FORMULA)
        if project and report in KEYS:
            try:
                if args.get("download"):
                    return export(project,report,args)
                result = model(project,report,args)
            except ValueError as exc:
                raise HTTPException(400,str(exc)) from exc
            def go(dest=report,**changes):
                return link(dest,project=project,**(result.get("state",{})|changes))
            ctx.update(result,go=go,saved_views=jobs.views(project,report),folder=str(jobs.root))
        return render("seo_report",**ctx)
    return view
