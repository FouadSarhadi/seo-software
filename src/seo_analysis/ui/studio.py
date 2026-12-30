"""Atlas-led local product. The shared host supplies transitional tool endpoints."""
from pathlib import Path
import sqlite3

from fastapi import HTTPException, Request
from fastapi.responses import RedirectResponse
from platformdirs import PlatformDirs
import uvicorn

from seo_analysis import PRODUCT_NAME
from seo_analysis.core.workspace import Workspace
from seo_analysis.ui.seo_reports import NAV, register_reports, report_url
from seo_analysis.ui.server import build_host
from seo_analysis.ui.site_audit import register_audits
from seo_analysis.ui.links import register_links
from seo_analysis.ui.providers import register_providers
from seo_analysis.ui.discovery import register_discovery
from seo_analysis.ui.insights import register_insights
from seo_analysis.ui.guide import TOOL_HELP
from seo_analysis.ui.entry import analyze
from seo_analysis.ui.project_locales import LANGUAGES, MARKETS
from seo_analysis.ui.dashboard import project_cards, register_dashboard

PORT = 8766
SECTIONS = ("Projects", "Site Performance", "Competitive Analysis", "Keyword Research",
            "Content Ideas", "Off-Page Optimization", "Extras", "Other")
SIDEBAR = tuple((name, items + ((("search-discovery", "Search Discovery"),) if name == "Extras" else ()))
                for name, (_, items) in zip(SECTIONS, NAV, strict=True))


def studio_workspace(root: Path | None = None):
    # This location is also part of the key for existing Google credentials.
    root = root or PlatformDirs("SEOStudio", appauthor=False).user_data_path
    return Workspace(root / "config.toml", root / "data", root / "exports")


def install_studio(app, history, render_template, verify_token, detail, artifact_path, gsc_summary,
                   ga4_summary, finding_labels, form):

    @app.get("/")
    def start(project: str = ""):
        project = project or getattr(app.state, "practice_home", "")
        destination = "dashboard" if project or len(history.projects()) == 1 else "projects"
        return RedirectResponse(report_url(destination, project=project), 303)

    @app.get("/studio/analyze")
    def search(project: str = "", query: str = "", kind: str = "auto"):
        return analyze(history, project, query, kind)

    def preferences(fields):
        country = fields.get("market","IR").strip().upper()
        language = fields.get("language","fa").strip().lower()
        if country not in MARKETS or language not in LANGUAGES:
            raise ValueError("Select a market and language from the lists.")
        return (country, language)

    @app.post("/seo/projects/defaults")
    async def update_defaults(request: Request):
        fields = await form(request)
        project = fields.get("project","")
        if not any(item["name"]==project for item in history.projects()):
            raise HTTPException(404,"Unknown project.")
        try:
            with history.transaction() as db:
                history.store_search_defaults(db,project,preferences(fields))
        except ValueError as exc:
            raise HTTPException(400,str(exc)) from exc
        return RedirectResponse(report_url("dashboard",project=project),303)

    @app.post("/seo/projects")
    async def create_project(request: Request):
        fields = await form(request)
        name = fields.get("name", "").strip()
        website = fields.get("website", "").strip()
        try:
            if len(name) > 120 or len(website) > 2048:
                raise ValueError("Project name or website is too long.")
            if website and "://" not in website:
                website = "https://"+website
            history.add_project(name, website=website, search_defaults=preferences(fields))
        except (ValueError, sqlite3.IntegrityError) as exc:
            message = "Project name already in use." if isinstance(exc, sqlite3.IntegrityError) else str(exc)
            return render("seo_report", report="projects", title="Projects", project="",
                          error=message, name=name, website=website, status_code=400,
                          pending=fields.get("pending","")[:512], pending_kind=fields.get("kind","auto"))
        if fields.get("pending"):
            return analyze(history, name, fields["pending"], fields.get("kind","auto"))
        return RedirectResponse(report_url("dashboard", project=name), 303)

    def render(view, *, status_code=200, **fields):
        if fields["report"] in ("projects","dashboard"):
            fields.update(markets=MARKETS,languages=LANGUAGES)
        if fields["report"] == "projects":
            fields["portfolio"] = project_cards(history, fields.get("project_order", "name"))
        if fields.get("project") and fields["report"] in ("dashboard","search-discovery"):
            fields["research_defaults"] = history.search_defaults(fields["project"])
        fields["practice"] = getattr(app.state,"practice",False)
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
                      studio_script="\n".join(Path(__file__).with_name(name).read_text("utf8") for name in ("studio.js","magic.js","audit_actions.js")))


def practice_app(root, samples, port):
    """Create an isolated preview using bundled fictional observations only."""
    from seo_analysis.app.runner import ToolRunner
    from seo_analysis.core import tools
    from seo_analysis.research.imports import ExportInput
    from seo_analysis.research.observation_bundle import ObservationBundle
    from seo_analysis.storage.history import History
    from seo_analysis.ui.dashboard import save
    from seo_analysis.ui.seo_reports import save_bundle

    workspace = studio_workspace(root)
    history = History(workspace)
    project = "Practice - example.test"
    history.add_project(project,website="https://example.test",search_defaults=("IR","fa"))
    save(history,project,dict(property="sc-domain:example.test",start="2026-01-01",end="2026-01-04"),
         [(samples/f"w2-{part}.csv").read_bytes() for part in ("chart","pages","page-queries")])
    for name in ("search","reference"):
        save_bundle(history,project,ObservationBundle.model_validate_json((samples/f"w3-{name}.json").read_bytes()))
    result = ToolRunner(workspace).run(tools.IMPORT,ExportInput(str(samples/"w3-catalog.csv"),"keywords",
        "Practice","2026-01-01",locale="fa-IR",device="mobile"),project=project,log=lambda _:None)
    if result.status!="succeeded":
        raise ValueError("Unable to load the practice catalog.")
    from seo_analysis.ui.discovery import TOOL, FILE
    from seo_analysis.ui.seo_reports import publish
    from seo_analysis.research.discovery import parse

    sample = samples/"practice-search.csv"
    source = dict(engine="Practice", market="IR", language="fa", device="mobile", observed="2026-01-01")
    rows = parse(sample.read_text("utf8"))
    from hashlib import sha256
    identity = sha256(sample.read_bytes()).hexdigest()
    publish(history,project,identity,TOOL,FILE,dict(source=source,rows=rows),source,dict(rows=len(rows)))
    history.add_project("Olive oil demo",website="https://olive.example.test",search_defaults=("US","en"))
    demo = ToolRunner(workspace).run(tools.IMPORT,ExportInput(str(samples/"olive-oil-example.csv"),
        "keywords","Illustrative demo","2026-01-01",locale="en-US"),project="Olive oil demo",log=lambda _:None)
    if demo.status!="succeeded":
        raise RuntimeError("Could not open keyword demo.")
    app = create_studio(workspace,port)
    from fastapi.responses import HTMLResponse

    app.state.practice = True
    app.state.practice_home = project
    app.state.practice_site = f"http://127.0.0.1:{port}/practice-site/"
    app.state.title_fixed = False

    from fastapi.responses import PlainTextResponse

    @app.get("/robots.txt", response_class=PlainTextResponse)
    def practice_robots():
        return ("User-agent: *\nAllow: /\n\nUser-agent: OAI-SearchBot\n"
                "User-agent: Google-Extended\nDisallow: /practice-site/cars\n")

    @app.get("/practice-site/", response_class=HTMLResponse)
    def sample_home():
        return ('<html><head><title>Practice garage</title><meta name="description" '
                'content="Cars and repairs"></head><body><h1>Visit our garage</h1>'
                '<p>Explore our range of cars and schedule a repair appointment.</p>'
                '<a href="cars">Cars</a><a href="missing-a">Old price list</a>'
                '<a href="missing-b">Retired model</a></body></html>')

    @app.get("/practice-site/cars", response_class=HTMLResponse)
    def sample_cars():
        title = "<title>Cars for sale</title>" if app.state.title_fixed else ""
        return f"<html><head>{title}</head><body><h1>Cars for sale</h1></body></html>"

    return app


def main():
    import sys
    from tempfile import TemporaryDirectory

    if "--practice" in sys.argv:
        with TemporaryDirectory(prefix="seo-practice-") as tmp:
            demo = practice_app(Path(tmp),Path("docs/seo-workspace"),PORT+1)
            print(f"{PRODUCT_NAME} Practice. Open http://127.0.0.1:{PORT+1}/")
            uvicorn.run(demo,host="127.0.0.1",port=PORT+1)
        return
    print(f"{PRODUCT_NAME} is starting. Open http://127.0.0.1:{PORT}/")
    uvicorn.run(create_studio(), host="127.0.0.1", port=PORT)


if __name__ == "__main__":
    main()
