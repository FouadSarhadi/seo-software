"""Atlas-led local product. The shared host supplies transitional tool endpoints."""
from pathlib import Path
import sqlite3

from fastapi import Request
from fastapi.responses import RedirectResponse
from platformdirs import PlatformDirs
import uvicorn

from seo_analysis.core.workspace import Workspace
from seo_analysis.ui.seo_reports import NAV, register_reports, report_url
from seo_analysis.ui.server import build_host
from seo_analysis.ui.site_audit import register_audits
from seo_analysis.ui.links import register_links
from seo_analysis.ui.providers import register_providers
from seo_analysis.ui.discovery import register_discovery
from seo_analysis.ui.insights import register_insights
from seo_analysis.ui.guide import TOOL_HELP
from seo_analysis.ui.dashboard import project_cards, register_dashboard

PORT = 8766
SECTIONS = ("Projects", "Site Performance", "Competitive Analysis", "Keyword Research",
            "Content Ideas", "Off-Page Optimization", "Extras", "Other")
SIDEBAR = tuple((name, items + ((("search-discovery", "Search Discovery"),) if name == "Extras" else ()))
                for name, (_, items) in zip(SECTIONS, NAV, strict=True))


def studio_workspace(root: Path | None = None):
    root = root or PlatformDirs("SEOStudio", appauthor=False).user_data_path
    return Workspace(root / "config.toml", root / "data", root / "exports")


def install_studio(app, history, render_template, verify_token, detail, artifact_path, gsc_summary,
                   ga4_summary, finding_labels, form):

    @app.get("/")
    def start(project: str = ""):
        destination = "dashboard" if project or len(history.projects()) == 1 else "projects"
        return RedirectResponse(report_url(destination, project=project), 303)

    @app.post("/seo/projects")
    async def create_project(request: Request):
        fields = await form(request)
        name = fields.get("name", "").strip()
        website = fields.get("website", "").strip()
        try:
            if len(name) > 120 or len(website) > 2048:
                raise ValueError("Project name or website is too long.")
            history.add_project(name, website=website)
        except (ValueError, sqlite3.IntegrityError) as exc:
            message = "Project name already in use." if isinstance(exc, sqlite3.IntegrityError) else str(exc)
            return render("seo_report", report="projects", title="Projects", project="",
                          error=message, name=name, website=website, status_code=400)
        return RedirectResponse(report_url("dashboard", project=name), 303)

    def render(view, *, status_code=200, **fields):
        if fields["report"] == "projects":
            fields["portfolio"] = project_cards(history, fields.get("project_order", "name"))
        fields.update(tool_help=TOOL_HELP, seo_nav=SIDEBAR, seo_url=report_url,
                      projects_url="/seo/projects", existing_label="Open supporting tool")
        return render_template(view, template="studio.html", status_code=status_code, **fields)

    register_providers(app, history, render, verify_token, detail, artifact_path)
    register_discovery(app, history, render, detail, artifact_path, verify_token, form)
    register_reports(app, history, render, verify_token, detail, artifact_path, gsc_summary,
                     ga4_summary, finding_labels, form,
                     links_view=register_links(app,history,detail,artifact_path,form,verify_token,report_url),
                     audits_view=register_audits(app, history, render, detail, artifact_path, form, finding_labels),
                     insights=register_insights(app, history, render, detail, artifact_path, form),
                     dashboard=register_dashboard(app, history, render, detail, artifact_path, verify_token))


def create_studio(workspace=None, port=PORT):
    return build_host(workspace or studio_workspace(), port, "/workbench", install_studio,
                      studio_script=Path(__file__).with_name("studio.js").read_text("utf8"))


def main():
    print(f"Open http://127.0.0.1:{PORT}/")
    uvicorn.run(create_studio(), host="127.0.0.1", port=PORT)


if __name__ == "__main__":
    main()
