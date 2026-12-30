"""Project data sources and offline search imports."""
import csv
from hashlib import sha256
import json

from fastapi import HTTPException, Request
from fastapi.responses import RedirectResponse
from starlette.concurrency import run_in_threadpool
from starlette.datastructures import UploadFile

from seo_analysis.research.observation_bundle import BUNDLE_TOOL
from seo_analysis.research.providers import read_serpapi
from seo_analysis.ui.discovery import FILE, TOOL
from seo_analysis.ui.seo_reports import publish, report_url, save_bundle
from seo_analysis.ui.uploads import export_form
from seo_analysis.research import public_sources, reliability, window_check
from seo_analysis.ui.keyword_routes import table_export


def save_import(history, project, raw, market, language, device, target):
    try:
        bundle, discovery = read_serpapi(raw, market, language, device, target)
    except (ValueError, KeyError, TypeError, RecursionError, OverflowError, csv.Error):
        # Never echo third-party payloads, validation input or key-bearing URLs.
        raise HTTPException(400, "Check the JSON, date, scope and organic results. Use one search per query per UTC day.") from None
    try:
        dataset = save_bundle(history, project, bundle)
        for data in discovery:
            data["dataset"] = dataset
            identity = sha256(json.dumps([TOOL, project, data]).encode()).hexdigest()
            publish(history, project, identity, TOOL, FILE, data,
                    dict(data["source"], dataset=dataset), {"rows": len(data["rows"])})
        return dataset
    except ValueError:
        raise HTTPException(409, "Check the saved searches for conflicting IDs or a changed target.") from None


def register_providers(app, history, render, verify, detail, artifact):
    @app.post("/seo/data-providers/windows")
    async def prepare_windows(request: Request):
        async with export_form(request,max_files=2) as fields:
            verify(fields.get("token"))
            project = fields.get("project")
            if project not in {p["name"] for p in history.projects()}:
                raise HTTPException(404)
            raw = []
            for name in ("forecast","labels"):
                upload = fields.get(name)
                if not isinstance(upload,UploadFile):
                    raise HTTPException(400,"Choose both CSV files.")
                data = await upload.read(5_000_001)
                if len(data)>5_000_000:
                    raise HTTPException(413,"Limit each file to 5 MB.")
                raw.append(data)
            try:
                report = await run_in_threadpool(window_check.reconcile,*raw)
            except (UnicodeError,csv.Error):
                raise HTTPException(400,"Use valid UTF-8 CSV files.") from None
            except ValueError as exc:
                raise HTTPException(400,str(exc)) from None
            identity = sha256(json.dumps([project,window_check.TOOL,report],sort_keys=True).encode()).hexdigest()
            rid = await run_in_threadpool(publish,history,project,identity,window_check.TOOL,
                window_check.FILE,report,{"model":report["model"]},{"rows":len(report["rows"])})
            return RedirectResponse(report_url("data-providers",project=project,windows=rid)+"#windows",303)

    @app.post("/seo/data-providers/validate")
    async def validate(request: Request):
        async with export_form(request) as fields:
            verify(fields.get("token"))
            project,upload = fields.get("project"),fields.get("validation_file")
            if not project or project not in {p["name"] for p in history.projects()}:
                raise HTTPException(404)
            if not isinstance(upload,UploadFile):
                raise HTTPException(400,"Choose a CSV file.")
            raw = await upload.read(5_000_001)
            if len(raw)>5_000_000:
                raise HTTPException(413)
            try:
                report = await run_in_threadpool(reliability.evaluate,raw)
            except (UnicodeError,csv.Error):
                raise HTTPException(400,"Use a UTF-8 CSV file.") from None
            except ValueError as exc:
                raise HTTPException(400,str(exc)) from None
            identity = sha256(json.dumps([project,reliability.TOOL,report],sort_keys=True).encode()).hexdigest()
            rid = await run_in_threadpool(publish,history,project,identity,reliability.TOOL,
                reliability.FILE,report,{"model":report["model"]},{"rows":len(report["rows"])})
            return RedirectResponse(report_url("data-providers",project=project,validation=rid)+"#validation",303)

    @app.post("/seo/data-providers/queries")
    async def import_queries(request: Request):
        async with export_form(request) as f:
            verify(f.get("token"))
            project = f.get("project")
            if project not in {p["name"] for p in history.projects()}:
                raise HTTPException(404)
            upload = f.get("queries")
            if not isinstance(upload, UploadFile):
                raise HTTPException(400, "Select a CSV file.")
            raw = await upload.read(5_000_001)
            if len(raw) > 5_000_000:
                raise HTTPException(413, "Limit the CSV to 5 MB.")
            try:
                data = await run_in_threadpool(
                    public_sources.query_report, raw,
                    *(f.get(k, "") for k in ("engine", "domain", "start", "end", "scope")),
                )
            except (ValueError, TypeError, AttributeError, csv.Error):
                raise HTTPException(400, "Check dates, domain and scope. Use one row per query with whole counts and positive total impressions.") from None
        return await store_snapshot(project, data)

    @app.post("/seo/data-providers/public")
    async def lookup(request: Request):
        async with export_form(request) as f:
            verify(f.get("token"))
            project = f.get("project")
            if project not in {p["name"] for p in history.projects()}:
                raise HTTPException(404)
            try:
                data = await run_in_threadpool(public_sources.collect, f.get("domain", ""), f.getlist("source"))
            except (ValueError, AttributeError, TypeError):
                raise HTTPException(400, "Select sources and use a domain like example.org for site checks.") from None
        return await store_snapshot(project, data)

    async def store_snapshot(project, data):
        identity = sha256(json.dumps([project, public_sources.TOOL, data]).encode()).hexdigest()
        rid = await run_in_threadpool(
            publish, history, project, identity, public_sources.TOOL, public_sources.FILE, data,
            {"domain": data["domain"], "observed": data["observed"], "engine": data.get("engine", "")}, {"providers": len(data["results"])},
        )
        return RedirectResponse(report_url("data-providers", project=project, snapshot=rid), 303)

    @app.get("/seo/data-providers")
    def sources(project: str = "", dataset: str = "", validation: str = "", export: str = "",
                windows: str = "", window_page: int = 1, outcome: str = "", panel: str = "sources", snapshot: str = ""):
        projects = history.projects()
        if not project and projects:
            project = projects[0]["name"]
        selected = next((p for p in projects if p["name"] == project), None)
        if project and not selected:
            raise HTTPException(404, "Unknown project.")
        reviews = [r for r in history.list_runs(project,archived=False)
                   if r["tool"]==reliability.TOOL and r["status"]=="succeeded"] if project else []
        checks = [r for r in history.list_runs(project,archived=False)
                  if r["tool"]==window_check.TOOL and r["status"]=="succeeded"] if project else []
        matched = None
        window_pages = 0
        if export in ("forecast","labels"):
            return table_export(export,window_check.FORECAST if export=="forecast" else window_check.LABEL,[])
        if windows:
            if not any(r["id"]==windows for r in checks):
                raise HTTPException(404,"Unknown project window check.")
            matched = json.loads(artifact(detail(windows),window_check.FILE).read_text("utf8"))
            if export=="exact":
                return table_export("exact-outcomes",reliability.FIELDS,window_check.exact_rows(matched))
            if export=="windows":
                return table_export("all-windows",window_check.OUTPUT,
                    ([row.get(k) for k in window_check.OUTPUT] for row in matched["rows"]))
            if outcome and outcome not in matched["counts"]:
                raise HTTPException(400,"Unknown window status.")
            visible = [r for r in matched["rows"] if not outcome or r["status"]==outcome]
            window_pages = (len(visible)+49)//50
            window_page = min(max(1,window_page),window_pages)
            matched["rows"] = visible[(window_page-1)*50:window_page*50]
        if export=="template":
            return table_export("validation-template",reliability.FIELDS,[])
        report = None
        if validation:
            if not any(r["id"]==validation for r in reviews):
                raise HTTPException(404,"Unknown validation report.")
            report = json.loads(artifact(detail(validation),reliability.FILE).read_text("utf8"))
            if export=="report":
                return table_export("validation",["Version","Model","Metric","Market","Segment","Source",
                    "Training rows","Training baseline","Loss","Split","Total","Predictions","Entities",
                    "Error","Baseline error","Bias","With bounds","Covered","Review"],
                    ([report["version"],report["model"],g["metric"],g["market"],g["segment"],g["source"],
                      g["train"],g["baseline"],g["loss"],p["split"],p["total"],p["scored"],p["entities"],
                      p["error"],p["naive"],p["bias"],p["bounded"],p["covered"],
                      " / ".join(g["reasons"]) or "Manual review required"]
                     for g in report["groups"] for p in g["periods"]))
        connections = {key: bool(project and history.google_connection(project, key)) for key in ("gsc", "ga4")}
        runs = history.provider_runs(project, BUNDLE_TOOL, TOOL) if project else []
        imports = [r for r in runs if r["tool"] == BUNDLE_TOOL and
                   r["parameters"].get("collector") == "SerpApi · user-confirmed"]
        if dataset and not any(r["id"] == dataset for r in imports):
            raise HTTPException(404, "Unknown project import.")
        imported = next((r for r in imports if r["id"] == dataset), None)
        related = [r for r in runs if r["tool"] == TOOL and dataset and r["parameters"].get("dataset") == dataset]
        snapshots = history.provider_runs(project, public_sources.TOOL, public_sources.TOOL) if project else []
        observation = None
        if snapshot:
            if not any(item["id"] == snapshot for item in snapshots):
                raise HTTPException(404, "Unknown project snapshot.")
            observation = json.loads(artifact(detail(snapshot), public_sources.FILE).read_text("utf8"))
        if windows or validation:
            panel = "advanced"
        elif dataset:
            panel = "imports"
        elif snapshot:
            panel = "imports" if observation and observation.get("engine") else "research"
        elif panel not in ("imports", "research", "advanced"):
            panel = "sources"
        return render("seo_report", report="data-providers", panel=panel, snapshots=snapshots,
                      observation=observation, title="Data providers", selected=selected,
                      validation=validation,review=report,reviews=reviews,
                      windows=windows,matched=matched,checks=checks,outcome=outcome,
                      window_page=window_page,window_pages=window_pages,
                      project=project, imported=imported, connections=connections, imports=imports, dataset=dataset,
                      related=sorted(related, key=lambda r: r["parameters"]["observed"], reverse=True))

    @app.post("/seo/data-providers")
    async def upload(request: Request):
        async with export_form(request) as fields:
            verify(fields.get("token"))
            project, file = fields.get("project"), fields.get("file")
            if project not in {p["name"] for p in history.projects()}:
                raise HTTPException(404, "Unknown project.")
            if fields.get("verified") != "yes" or not isinstance(file, UploadFile):
                raise HTTPException(400, "Choose a file and confirm the search scope.")
            raw = await file.read(5_000_001)
            if len(raw) > 5_000_000:
                raise HTTPException(413, "Choose a file of 5 MB or less.")
            dataset = await run_in_threadpool(save_import, history, project, raw,
                fields.get("market", "").strip().upper(), fields.get("language", "").strip().lower(),
                fields.get("device", ""), fields.get("target", "").strip())
        return RedirectResponse(report_url("data-providers", project=project, dataset=dataset), 303)
