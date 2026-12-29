"""Translate a user's explicit search into a read-only, scoped Sherlock report."""

from urllib.parse import urlsplit

from fastapi import HTTPException
from fastapi.responses import RedirectResponse

from seo_analysis.core.tools import IMPORT
from seo_analysis.research.competitive import target
from seo_analysis.ui.seo_reports import report_url


def classify(query, kind="auto"):
    term = query.strip()
    if not term or len(term)>512 or any(ord(ch)<32 for ch in term):
        raise ValueError("Enter one website or search phrase of up to 512 characters.")
    if kind=="keyword":
        return "keyword",term
    if kind=="auto":
        if "://" not in term and ("." not in term or any(c.isspace() for c in term)):
            return "keyword",term
        raw = urlsplit(term if "://" in term else "https://"+term)
        kind = "url" if raw.path not in ("","/") or raw.query or raw.port else "domain"
    return kind,target(term,kind)


def choose_catalog(history, project, preferences):
    """Pin the newest dated matching import, leaving device unrestricted."""
    options = []
    for run in history.list_runs(project,archived=False):
        if run["tool"] != IMPORT.id or run["status"]!="succeeded":
            continue
        meta = history.show(run["id"])["manifest"]["parameters"]
        if meta.get("kind")!="keywords":
            continue
        locale = (meta.get("locale") or "").replace("_","-").casefold()
        if preferences and locale != f"{preferences['language']}-{preferences['market']}".casefold():
            continue
        options.append((meta.get("observed") or "",run["started"],run["id"]))
    return max(options)[2] if options else ""


def analyze(history, project, query, kind):
    projects = history.projects()
    if project and project not in {p["name"] for p in projects}:
        raise HTTPException(404,"Unknown project.")
    try:
        mode, value = classify(query,kind)
    except ValueError:
        return RedirectResponse(report_url("projects",project=project,invalid_search=1),303)
    if not project and len(projects)==1:
        project = projects[0]["name"]
    if not project:
        return RedirectResponse(report_url("projects",pending=value,pending_kind=mode),303)
    if mode=="keyword":
        prefs = history.search_defaults(project)
        catalog = choose_catalog(history,project,prefs)
        return RedirectResponse(report_url("keyword-magic-tool",project=project,seed=value,catalog=catalog or "matching",
                    region=prefs.get("market"),language=prefs.get("language")),303)
    return RedirectResponse(report_url("domain-overview",project=project,target=value,mode=mode,auto_scope=1),303)
