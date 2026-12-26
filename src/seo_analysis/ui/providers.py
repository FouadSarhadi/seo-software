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


def register_providers(app, history, render, verify):
    @app.get("/seo/data-providers")
    def sources(project: str = "", dataset: str = ""):
        projects = history.projects()
        if not project and projects:
            project = projects[0]["name"]
        selected = next((p for p in projects if p["name"] == project), None)
        if project and not selected:
            raise HTTPException(404, "Unknown project.")
        connections = {key: bool(project and history.google_connection(project, key)) for key in ("gsc", "ga4")}
        runs = history.provider_runs(project, BUNDLE_TOOL, TOOL) if project else []
        imports = [r for r in runs if r["tool"] == BUNDLE_TOOL and
                   r["parameters"].get("collector") == "SerpApi · user-confirmed"]
        if dataset and not any(r["id"] == dataset for r in imports):
            raise HTTPException(404, "Unknown project import.")
        imported = next((r for r in imports if r["id"] == dataset), None)
        related = [r for r in runs if r["tool"] == TOOL and dataset and r["parameters"].get("dataset") == dataset]
        return render("seo_report", report="data-providers", title="Data providers", selected=selected,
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
