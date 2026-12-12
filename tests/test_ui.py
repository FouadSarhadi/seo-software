import json
from io import BytesIO
from pathlib import Path
import time
from threading import Event
from uuid import uuid4
from zipfile import ZipFile
from bs4 import BeautifulSoup
from fastapi.testclient import TestClient

from seo_analysis import cli
from seo_analysis.app.runner import ToolRunner
from seo_analysis.connectors import google as google_connector
from seo_analysis.core import tools
from seo_analysis.core.workspace import Workspace
from seo_analysis.storage.history import History
from seo_analysis.storage.removal import remove_saved_data
from seo_analysis.research import sources
from seo_analysis.web.fetch import Fetcher
from seo_analysis.ui.audit_read import load_audit
from seo_analysis.ui.server import create_app
from seo_analysis.web.crawl import CrawlConfig


def test_ui_end_to_end(site, tmp_path):
    origin = "http://127.0.0.1:8972"
    ws = Workspace(tmp_path / "config", tmp_path / "data", tmp_path / "exports")
    site.add("/robots.txt", f"User-agent: *\nSitemap: {site.base}/map")
    site.add("/map", f"<urlset><url><loc>{site.base}/</loc></url></urlset>")
    site.add("/", "<html><main>متن فارسی مقاله</main></html>")
    with TestClient(create_app(ws, 8972), base_url=origin) as client:
        home = client.get("/")
        token = BeautifulSoup(home.text, "html.parser").select_one("input[name=token]")["value"]
        assert client.get("/", headers={"Host":"elsewhere"}).status_code == 403
        assert client.post("/audit", data={"url":site.base,"token":token}).status_code == 403
        assert client.post("/audit", headers={"Origin": origin}, data={"url":site.base}).status_code == 403
        reply = client.post("/audit", headers={"Origin": origin}, data={"url":site.base,"token":token,"local":"on"})
        for _ in range(100):
            reply = client.get(reply.url)
            if "/runs/" in str(reply.url):
                break
            time.sleep(.05)
        dom = BeautifulSoup(reply.text, "html.parser")
        assert dom.h1.text == "Run results"
        assert dom.select_one('nav.tabs a[aria-current="page"]').get_text(strip=True) == "Overview"
        assert "at least two eligible pages" in reply.text
        run_path = reply.url.path
        pages_tab = BeautifulSoup(client.get(run_path, params={"tab": "pages"}).text, "html.parser")
        evidence = pages_tab.select_one('a[href*="/evidence/"]')
        assert evidence.text == "/"
        page = client.get(evidence["href"])
        assert page.status_code == 200 and "متن فارسی مقاله" in page.text
        assert "3 words" in page.text
        exports = BeautifulSoup(client.get(run_path, params={"tab": "exports"}).text, "html.parser")
        assert client.get(exports.select_one('a[href$="inventory.csv"]')["href"]).status_code == 200
        technical = exports.find("summary", string="Technical files").parent
        assert not technical.has_attr("open")
        assert technical.select_one('a[href$="snapshot.jsonl"]')
        history = BeautifulSoup(client.get("/history").text, "html.parser")
        archive = history.select_one(f'form[action="{run_path}/archive"]')
        request = {"token": archive.select_one('input[name="token"]')["value"], "action": "archive"}
        assert client.post(archive["action"], data=request).status_code == 403
        headers = {"Origin": origin}
        assert client.post(archive["action"], headers=headers, data=request).status_code == 200
        assert History(ws).reindex()["indexed"] == 1
        assert run_path not in client.get("/").text
        assert run_path not in client.get("/history").text
        archived = client.get("/history?archived=true")
        assert run_path in archived.text and "Restore" in archived.text
        assert client.get(run_path).status_code == 200
        archived_exports = BeautifulSoup(client.get(run_path, params={"tab": "exports"}).text, "html.parser")
        assert client.get(archived_exports.select_one('a[href$="inventory.csv"]')["href"]).status_code == 200
        assert client.post(archive["action"], headers=headers, data=request | {"action": "restore"}).status_code == 200
        assert run_path in client.get("/history").text
        assert run_path not in client.get("/history?archived=true").text


def test_ui_projects_list_and_explicit_target_forms(tmp_path):
    origin = "http://127.0.0.1:8972"
    ws = Workspace(tmp_path / "config", tmp_path / "data", tmp_path / "exports")
    with TestClient(create_app(ws, 8972), base_url=origin) as client:
        initial = BeautifulSoup(client.get("/projects").text, "html.parser")
        token = initial.select_one('input[name="token"]')["value"]
        assert initial.find("summary", string="Create project").parent.select_one('input[name="url"]')
        name = "SEO & content + فارسی"
        headers = {"Origin": origin}
        created = client.post("/projects", headers=headers,
                              data={"token": token, "name": name, "url": "https://example.com/"})
        listing = BeautifulSoup(created.text, "html.parser")
        assert listing.select_one('form[action="/targets"]') is None
        project = listing.find("a", string=name)["href"]
        detail = BeautifulSoup(client.get(project).text, "html.parser")
        assert detail.find("strong", string="Website")
        add_target = detail.find("summary", string="Add target").parent
        assert not add_target.has_attr("open")
        saved = client.post("/targets", headers=headers,
                            data={"token": token, "project": name, "name": "Blog", "url": "https://example.com/blog"})
        assert BeautifulSoup(saved.text, "html.parser").find("strong", string="Blog")
        assert name in [option.text for option in BeautifulSoup(client.get("/").text, "html.parser")
                        .select('select[name="project"] option')]


def test_ui_cancel_interrupts_retry_and_preserves_observations(site, tmp_path):
    origin = "http://127.0.0.1:8972"
    ws = Workspace(tmp_path / "config", tmp_path / "data", tmp_path / "exports")
    site.add("/robots.txt", f"User-agent: *\nSitemap: {site.base}/map")
    site.add("/map", "<urlset>" + "".join(
        f"<url><loc>{site.base}/{path}</loc></url>" for path in ("ok", "busy")
    ) + "</urlset>")
    site.add("/ok", "<html><main>Completed page</main></html>")
    retry_requested = Event()

    def busy(_):
        retry_requested.set()
        return 503, [("Retry-After", "30")], b"Retry later"

    site.routes["/busy"] = busy
    with TestClient(create_app(ws, 8972), base_url=origin) as client:
        token = BeautifulSoup(client.get("/").text, "html.parser").select_one("input[name=token]")["value"]
        headers = {"Origin": origin}
        submitted = client.post("/audit", headers=headers, follow_redirects=False,
                                data={"url": site.base, "token": token, "local": "on"})
        job = submitted.headers["location"]
        assert retry_requested.wait(5)
        cancelled = client.post(f"{job}/cancel", headers=headers, data={"token": token})
        assert cancelled.status_code == 200
        deadline = time.monotonic() + 5
        while time.monotonic() < deadline:
            result = client.get(job, follow_redirects=False)
            if result.status_code == 303:
                break
            time.sleep(.05)
        assert result.status_code == 303
        run_id = result.headers["location"].rsplit("/", 1)[-1]
        directory = ws.runs_dir / run_id
        manifest = json.loads((directory / "run.json").read_text(encoding="utf-8"))
        assert manifest["status"] == "cancelled"
        assert manifest["counts"]["observed"] == 1
        assert site.hits["/busy"] == 1
        results_page = client.get(result.headers["location"], params={"tab": "pages"})
        evidence_link = BeautifulSoup(results_page.text, "html.parser").find("a", string="/ok")
        assert client.get(evidence_link["href"]).status_code == 200


def test_ui_clean_five_page_sample_shows_every_evidence_link(site, tmp_path):
    """A limit-reached audit with zero findings must still list its five observed pages."""
    origin = "http://127.0.0.1:8972"
    ws = Workspace(tmp_path / "config", tmp_path / "data", tmp_path / "exports")
    site.add("/robots.txt", f"User-agent: *\nSitemap: {site.base}/map")
    site.add("/map", "<urlset>" + "".join(
        f"<url><loc>{site.base}/page-{i}</loc></url>" for i in range(6)
    ) + "</urlset>")
    topics = [
        "Orchids reproduce through pollen transferred between specialized flowers.",
        "Glaciers accumulate compacted snow and reshape mountainous valleys.",
        "Satellites orbit the planet using carefully calculated trajectories.",
        "Pottery makers fire clay vessels inside extremely hot kilns.",
        "Octopuses use flexible arms to manipulate objects on the seabed.",
        "Astronomers study stellar spectra to measure distant temperatures.",
    ]
    for i, body in enumerate(topics):
        url = f"{site.base}/page-{i}"
        site.add(f"/page-{i}", (
            f'<html><head><title>{body.split()[0]} guide</title>'
            f'<meta name="description" content="{body}">'
            f'<link rel="canonical" href="{url}"></head>'
            f'<body><main><h1>{body.split()[0]} overview</h1><p>{body}</p></main></body></html>'
        ))
    with TestClient(create_app(ws, 8972), base_url=origin) as client:
        token = BeautifulSoup(client.get("/").text, "html.parser").select_one("input[name=token]")["value"]
        response = client.post("/audit", headers={"Origin": origin},
                               data={"url": site.base, "token": token, "pages": "5", "local": "on"})
        for _ in range(150):
            response = client.get(response.url)
            if "/runs/" in str(response.url):
                break
            time.sleep(.05)
        assert "/runs/" in str(response.url)
        dom = BeautifulSoup(response.text, "html.parser")
        assert dom.select_one(".badge").get_text(strip=True) == "partial"
        assert "A capped sample." in dom.get_text(" ", strip=True)
        assert "Reached the configured limit" not in dom.get_text(" ", strip=True)
        assert "0 findings" in dom.get_text(" ", strip=True)
        pages_tab = BeautifulSoup(client.get(response.url.path, params={"tab": "pages"}).text, "html.parser")
        links = pages_tab.select('a[href*="/evidence/"]')
        assert len(links) == 5
        for link in links:
            evidence = client.get(link["href"])
            assert evidence.status_code == 200
            assert f"{site.base}{link.text}" in evidence.text


def test_ui_page_table_paginates_filters_and_opens_exact_counts(tmp_path):
    """The table slices 30 rows, keeps filters in the URL and reproduces each overview count."""
    ws = Workspace(tmp_path / "config", tmp_path / "data", tmp_path / "exports")
    rid = uuid4().hex
    folder = ws.runs_dir / rid
    folder.mkdir(parents=True)
    pages = []
    for i in range(35):
        url = f"https://example.com/page-{i+1}"
        page = {"evidence_id": f"page-{i+1:06d}", "url": url, "final_url": url, "first_status": 200,
                "final_status": 200, "chain": [], "effective_indexability": "indexable",
                "indexability_reason": "no noindex or none directive for Googlebot",
                "title": f"Page {i+1}", "words": 5, "depth": 0,
                "observed_at": "2026-11-22T00:00:00+00:00"}
        if i >= 33:
            page.update(final_status=301, final_url=f"https://example.com/moved-{i+1}",
                        chain=[url, f"https://example.com/moved-{i+1}"])
        pages.append(page)
    (folder / "snapshot.jsonl").write_text("\n".join(json.dumps(page) for page in pages) + "\n", encoding="utf-8")
    observations = folder / "observations"
    observations.mkdir()
    for page in pages:
        (observations / f"{page['evidence_id']}.json").write_text(json.dumps(page), encoding="utf-8")
    findings = [{"category": "review", "rule": "seo.missing-meta", "detail": f"Finding {i+1}",
                 "evidence_ids": [pages[i]["evidence_id"]]} for i in range(32)]
    (folder / "findings.json").write_text(json.dumps({"findings": findings}), encoding="utf-8")
    manifest = {
        "run_id": rid, "tool_id": "seo.audit", "status": "succeeded", "project": None,
        "saved_target": None, "started_at": "2026-11-22T00:00:00Z", "finished_at": "2026-11-22T00:00:01Z",
        "parameters": {"source": "https://example.com/", "limit": 35},
        "counts": {"observed": 35, "findings": 32, "redirecting": 2, "errors": 0},
        "warnings": [], "artifacts": ["findings.json", "snapshot.jsonl"],
    }
    (folder / "run.json").write_text(json.dumps(manifest), encoding="utf-8")
    History(ws).index(folder)

    def rows(text):
        return [row for row in BeautifulSoup(text, "html.parser").select("table tr") if row.find("td")]

    with TestClient(create_app(ws, 8972), base_url="http://127.0.0.1:8972") as client:
        base = f"/runs/{rid}"
        first = client.get(base, params={"tab": "pages"})
        assert len(rows(first.text)) == 30 and "1–30 of 35" in first.text
        second = client.get(base, params={"tab": "pages", "page": 2})
        assert len(rows(second.text)) == 5 and "31–35 of 35" in second.text
        assert "Previous" in second.text
        clamped = client.get(base, params={"tab": "pages", "page": 99})
        assert "31–35 of 35" in clamped.text
        redirecting = rows(client.get(base, params={"tab": "pages", "redirect": "any"}).text)
        assert len(redirecting) == 2
        assert "moved-35" in " ".join(row.get_text(" ", strip=True) for row in redirecting)
        filtered_rule = client.get(base, params={"tab": "pages", "rule": "seo.missing-meta"})
        assert "1–30 of 32" in filtered_rule.text
        single = rows(client.get(base, params={"tab": "pages", "url_q": "page-35"}).text)
        assert len(single) == 1 and "/page-35" in single[0].get_text(" ", strip=True)
        evidence_page = client.get(single[0].find("a", href=True)["href"])
        assert evidence_page.status_code == 200
        back = BeautifulSoup(evidence_page.text, "html.parser").find("a", string="Back to results")["href"]
        assert back.startswith(f"/runs/{rid}?") and "url_q=page-35" in back
        spoofed = client.get(f"/runs/{rid}/evidence/{pages[34]['evidence_id']}", params={"back": "//evil.test"})
        assert "evil.test" not in spoofed.text
        empty = client.get(base, params={"tab": "pages", "url_q": "nothing-matches"})
        assert "No observed pages match these filters." in empty.text
        legacy = BeautifulSoup(client.get(base, params={"url_q": "page-35"}).text, "html.parser")
        assert legacy.select_one('input[name="url_q"]')["value"] == "page-35"
        detail = BeautifulSoup(client.get(base, params={"tab": "findings", "rule": "seo.missing-meta"}).text,
                               "html.parser")
        assert detail.find("h3", string="What was observed") and detail.find("h3", string="Why it matters")
        assert len(detail.select('a[href*="/evidence/"]')) == 20
        assert "Showing the first 20 of 32 affected pages." in detail.get_text(" ", strip=True)
        # The spreadsheet covers every matching page, not just the 30 on screen.
        csv_text = client.get(base + "/pages.csv", params={"rule": "seo.missing-meta"}).text
        assert csv_text.splitlines()[0].lstrip("\ufeff").startswith("# SEO Analysis page export")
        csv_rows = [line for line in csv_text.splitlines() if line and not line.lstrip("\ufeff").startswith("#")]
        assert len(csv_rows) == 33 and csv_rows[0].startswith("URL,URL (decoded),Final URL")


def test_ui_runs_saved_checks_offline_and_matches_cli(site, tmp_path, capsys):
    origin = "http://127.0.0.1:8972"
    ws = Workspace(tmp_path / "config.toml", tmp_path / "data", tmp_path / "exports")
    ws.config_file.write_text('[paths]\ndata_dir = "data"', encoding="utf-8")
    site.add("/map", f"<urlset><url><loc>{site.base}/one</loc></url><url><loc>{site.base}/gone</loc></url></urlset>")
    site.add("/one", '<html><main>Article</main><a href="/gone">Missing</a><a href="/outside">Unobserved</a></html>')
    audit = ToolRunner(ws).run(tools.AUDIT, CrawlConfig(site.base + "/map", "", delay=0, allow_local=True), log=lambda _: None)
    hits = dict(site.hits)
    base = f"/runs/{audit.run_id}"
    assert cli.main(["--config-file", str(ws.config_file), "check", "--run", audit.run_id, "--json"]) == 0
    check = json.loads(capsys.readouterr().out)
    with TestClient(create_app(ws, 8972), base_url=origin) as client:
        dom = BeautifulSoup(client.get(base, params={"tab": "exports"}).text, "html.parser")
        form = dom.select_one(f'form[action="{base}/checks"]')
        token = form.select_one('input[name="token"]')["value"]
        assert client.post(form["action"], data={"token": token}).status_code == 403
        reply = client.post(form["action"], headers={"Origin": origin}, data={"token": token, "check": "all"})
        assert reply.is_success
        dom = BeautifulSoup(reply.text, "html.parser")
        assert dom.select_one(f'a[href="{base}"]')
        evidence = dom.select_one(f'a[href^="{base}/evidence/"]')
        assert client.get(evidence["href"]).is_success
        json_link = dom.select_one('a[href$="checks.json"]')["href"]
        assert client.get(json_link).json() == json.loads((Path(check["out_dir"]) / "checks.json").read_text(encoding="utf-8"))
        assert client.get(dom.select_one('a[href$="checks.csv"]')["href"]).is_success
        assert "Unknown (target not observed)" in client.get(reply.url, params={"category": "links", "q": "unknown"}).text
        broken = client.get(reply.url, params={"category": "broken-links"}).text
        assert "Observed HTTP error" in broken and "/outside" not in broken

        snapshot = Path(audit.out_dir) / "snapshot.jsonl"
        rows = [json.loads(line) for line in snapshot.read_text(encoding="utf-8").splitlines()]
        rows[0]["markup"].pop("assets")
        snapshot.write_text("\n".join(json.dumps(row) for row in rows) + "\n", encoding="utf-8")
        older = client.post(form["action"], headers={"Origin": origin}, data={"token": token, "check": "assets"})
        assert "Technical checks · partial" in older.text and "markup fields unavailable: 1" in older.text
    assert site.hits == hits


def test_ui_feed_failure_explains_the_source_and_offers_recovery(site, tmp_path, monkeypatch):
    origin = "http://127.0.0.1:8972"
    monkeypatch.setattr(sources, "Fetcher", lambda *args, **kwargs: Fetcher(*args, **kwargs, allow_local=True))
    site.add("/robots.txt", "User-agent: *\n")
    site.add("/page", '<!doctype html><html><head><link rel="alternate" type="application/rss+xml" '
                      'href="/feed.xml"></head><body>Home</body></html>', ctype="text/html")
    ws = Workspace(tmp_path / "config", tmp_path / "data", tmp_path / "exports")
    with TestClient(create_app(ws, 8972), base_url=origin) as client:
        form = client.get("/tools/research")
        token = BeautifulSoup(form.text, "html.parser").select_one("input[name=token]")["value"]
        reply = client.post("/tools/research/feed", headers={"Origin": origin},
                            data={"token": token, "url": site.base + "/page?token=SECRET",
                                  "max_items": "25", "host": "example.org"})
        assert reply.status_code == 200
        assert "Feed import failed" in reply.text
        assert "returned an HTML page" in reply.text
        assert "SECRET" not in reply.text
        assert "Use this feed" in reply.text and site.base + "/feed.xml" in reply.text
        assert "Edit source" in reply.text
        assert "normalized.csv" not in reply.text and "requests.json" not in reply.text
        assert reply.url.path.startswith("/runs/") and "host=example.org" in str(reply.url)

        links = BeautifulSoup(reply.text, "html.parser").select('a[href*="/tools/research?url="]')
        edit = next(link for link in links if link.text.strip() == "Edit source")
        reopened = client.get(edit["href"])
        assert reopened.status_code == 200
        assert f'value="{site.base}/page"' in reopened.text


def test_ui_overview_and_task_navigation_guide_a_first_session(tmp_path):
    origin = "http://127.0.0.1:8972"
    ws = Workspace(tmp_path / "config", tmp_path / "data", tmp_path / "exports")
    with TestClient(create_app(ws, 8972), base_url=origin) as client:
        home = BeautifulSoup(client.get("/").text, "html.parser")
        assert home.h1.text == "Your workbench"
        assert home.select_one('form[action="/projects"]')
        assert home.select_one('a[href="/audit/new"]')
        tasks = {link.get_text(strip=True): link["href"] for link in home.select("nav.tasks a")}
        assert tasks == {"Overview": "/", "SEO workspace": "/seo", "Website audit": "/audit/new",
                         "Keyword and competitor research": "/tools/research",
                         "Search and traffic": "/tools/search-traffic", "Site QA": "/tools/site-qa",
                         "History": "/history", "Review queue": "/review-queue", "Content brief": "/brief",
                         "Manage saved data": "/history/data"}
        assert home.select_one('nav.tasks a[aria-current="page"]').get_text(strip=True) == "Overview"

        start = BeautifulSoup(client.get("/audit/new").text, "html.parser")
        assert start.h1.text == "Start an audit"
        assert "page cap" in start.text and start.select_one('select[name="project"]')
        assert start.select_one('nav.tasks a[aria-current="page"]').get_text(strip=True) == "Website audit"

        traffic = BeautifulSoup(client.get("/tools/search-traffic").text, "html.parser")
        assert traffic.h1.text.startswith("Search and traffic")
        assert "Not connected" in traffic.text
        assert traffic.select_one('nav.tasks a[aria-current="page"]').get_text(strip=True) == "Search and traffic"


def test_ui_overview_centers_the_selected_project(site, tmp_path):
    origin = "http://127.0.0.1:8972"
    ws = Workspace(tmp_path / "config", tmp_path / "data", tmp_path / "exports")
    site.add("/robots.txt", f"User-agent: *\nSitemap: {site.base}/map")
    site.add("/map", f"<urlset><url><loc>{site.base}/</loc></url></urlset>")
    site.add("/", "<html><main>نمونه متن</main></html>")
    with TestClient(create_app(ws, 8972), base_url=origin) as client:
        token = BeautifulSoup(client.get("/audit/new").text, "html.parser").select_one("input[name=token]")["value"]
        headers = {"Origin": origin}
        client.post("/projects", headers=headers, data={"token": token, "name": "Acme", "url": site.base})
        client.post("/targets", headers=headers, data={"token": token, "project": "Acme",
                                                       "name": "Blog", "url": site.base})
        reply = client.post("/audit", headers=headers, data={"url": site.base, "token": token, "local": "on",
                                                             "project": "Acme", "pages": "5"})
        for _ in range(200):
            reply = client.get(reply.url)
            if "/runs/" in str(reply.url):
                break
            time.sleep(.05)
        run_path = reply.url.path
        overview = BeautifulSoup(client.get("/").text, "html.parser")
        assert overview.h1.text == "Acme"
        assert overview.select_one('select[name="project"] option[selected]').get_text(strip=True) == "Acme"
        assert overview.find("h2", string="Targets") and "Blog" in overview.text
        latest = overview.find("h2", string="Latest audit").find_next("a", href=run_path)
        assert latest is not None
        assert overview.find("h2", string="Recent work in this project")
        assert overview.select_one(f'a[href="{run_path}"]')
        assert "Website audit" in overview.text and "seo.audit" not in overview.text
        client.post("/projects", headers=headers, data={"token": token, "name": "Beta"})
        beta = BeautifulSoup(client.get("/?project=Beta").text, "html.parser")
        assert beta.h1.text == "Beta"
        assert "No audits for this project yet." in beta.text
        assert beta.select_one(f'a[href="{run_path}"]') is None
        assert overview.select_one('form.switcher[action="/"]')
        assert BeautifulSoup(client.get("/?project=Acme").text, "html.parser").select_one(f'a[href="{run_path}"]')


def test_ui_standalone_report_and_bundle_are_self_contained(tmp_path):
    ws = Workspace(tmp_path / "config", tmp_path / "data", tmp_path / "exports")
    rid = uuid4().hex
    folder = ws.runs_dir / rid
    folder.mkdir(parents=True)
    pages = [
        {"evidence_id": "page-000001", "url": "https://example.com/آزمون", "final_url": "https://example.com/آزمون",
         "first_status": 200, "final_status": 200, "chain": [], "effective_indexability": "indexable",
         "indexability_reason": "no noindex or none directive for Googlebot", "title": "صفحه آزمون",
         "words": 12, "depth": 0, "observed_at": "2026-11-22T00:00:00+00:00"},
        {"evidence_id": "page-000002", "url": "https://example.com/b", "final_url": "https://example.com/b",
         "first_status": 200, "final_status": 200, "chain": [], "effective_indexability": "indexable",
         "indexability_reason": "", "title": "B", "words": 8, "depth": 0,
         "observed_at": "2026-11-22T00:00:00+00:00"},
    ]
    (folder / "snapshot.jsonl").write_text(
        "\n".join(json.dumps(page, ensure_ascii=False) for page in pages) + "\n", encoding="utf-8")
    observations = folder / "observations"
    observations.mkdir()
    for page in pages:
        (observations / f"{page['evidence_id']}.json").write_text(
            json.dumps(page, ensure_ascii=False), encoding="utf-8")
    (folder / "findings.json").write_text(json.dumps({"schema_version": 1, "findings": [
        {"category": "review", "rule": "content.overlap", "detail": "<script>alert(1)</script>",
         "evidence_ids": ["page-000001", "page-000002"]}]}), encoding="utf-8")
    (folder / "analysis_manifest.json").write_text(json.dumps({
        "config": {"settings": {"thr_dup": 0.35}},
        "limitations": ["Similarity is not proof of cannibalization."]}), encoding="utf-8")
    manifest = {"run_id": rid, "tool_id": "seo.audit", "status": "succeeded", "project": None,
                "saved_target": None, "started_at": "2026-11-22T00:00:00Z",
                "finished_at": "2026-11-22T00:00:02Z", "parameters": {"source": "https://example.com/"},
                "counts": {"observed": 2, "findings": 1}, "warnings": [], "tool_version": "0.4.0",
                "artifacts": ["analysis_manifest.json", "findings.json", "snapshot.jsonl"]}
    (folder / "run.json").write_text(json.dumps(manifest), encoding="utf-8")
    History(ws).index(folder)
    with TestClient(create_app(ws, 8972), base_url="http://127.0.0.1:8972") as client:
        report = client.get(f"/runs/{rid}/report.html")
        assert report.status_code == 200 and "text/html" in report.headers["content-type"]
        html = report.text
        assert "<script>alert(1)</script>" not in html and "&lt;script&gt;" in html
        assert "/runs/" not in html
        assert "https://example.com/آزمون" in html
        assert 'id="f-1"' in html and 'href="#f-1"' in html and "What to check next." in html

        bundle = client.get(f"/runs/{rid}/bundle.zip")
        assert bundle.status_code == 200 and bundle.headers["content-type"] == "application/zip"
        with ZipFile(BytesIO(bundle.content)) as archive:
            names = set(archive.namelist())
            index = json.loads(archive.read("index.json"))
        assert {"index.json", "crawl/snapshot.jsonl", "analysis/findings.json",
                "analysis/analysis_manifest.json", "diagnostics/run.json"} <= names
        assert index["schema_version"] == 1 and index["run"]["run_id"] == rid
        assert index["thresholds"] == {"thr_dup": 0.35}
        assert index["joins"][0]["from_field"] == "evidence_ids[]"
        assert any(item["file"] == "observations/" for item in index["skipped"])
        snapshot = next(item for item in index["files"] if item["path"] == "crawl/snapshot.jsonl")
        assert snapshot["rows"] == 2 and snapshot["grain"] == "one observed page"
        assert "token" not in json.dumps(index).lower()


def test_ui_exports_hide_outputs_a_run_cannot_produce(tmp_path):
    ws = Workspace(tmp_path / "config", tmp_path / "data", tmp_path / "exports")
    rid = uuid4().hex
    folder = ws.runs_dir / rid
    folder.mkdir(parents=True)
    manifest = {"run_id": rid, "tool_id": "seo.audit", "status": "cancelled", "project": None,
                "saved_target": None, "started_at": "2026-11-22T00:00:00Z", "finished_at": None,
                "parameters": {"source": "https://example.com/"}, "counts": {}, "warnings": [], "artifacts": []}
    (folder / "run.json").write_text(json.dumps(manifest), encoding="utf-8")
    History(ws).index(folder)
    with TestClient(create_app(ws, 8972), base_url="http://127.0.0.1:8972") as client:
        exports = client.get(f"/runs/{rid}", params={"tab": "exports"}).text
        assert "Not available" in exports and "no page snapshot" in exports


def _vault(monkeypatch):
    """A deterministic stand-in for the OS credential store."""
    class Vault:
        def get_password(self, *args, **kwargs):
            return None

        def set_password(self, *args, **kwargs):
            return None

        def delete_password(self, *args, **kwargs):
            return None

    monkeypatch.setattr(google_connector, "native_keyring", lambda extra="google": Vault())


def _saved_run(ws, manifest, files):
    folder = ws.runs_dir / manifest["run_id"]
    folder.mkdir(parents=True)
    for name, content in files.items():
        (folder / name).write_text(content, encoding="utf-8")
    (folder / "run.json").write_text(json.dumps(manifest), encoding="utf-8")
    History(ws).index(folder)
    return folder


def test_ui_search_traffic_shows_connection_state_datasets_and_the_journey(tmp_path):
    ws = Workspace(tmp_path / "config", tmp_path / "data", tmp_path / "exports")
    History(ws).add_project("Acme", website="https://example.org/")
    pull = uuid4().hex
    _saved_run(ws, {"run_id": pull, "tool_id": "google.search-analytics", "status": "succeeded", "project": "Acme",
                    "saved_target": None, "started_at": "2026-11-20T00:00:00Z",
                    "finished_at": "2026-11-20T00:00:05Z",
                    "parameters": {"start": "2026-11-01", "end": "2026-11-20"}, "counts": {"rows": 7},
                    "warnings": [], "artifacts": ["dataset.json"]},
               {"dataset.json": json.dumps({"schema_version": 1, "source": {"kind": "gsc"}, "rows": [{"query": "x"}]})})
    audit = uuid4().hex
    _saved_run(ws, {"run_id": audit, "tool_id": "seo.audit", "status": "partial", "project": "Acme",
                    "saved_target": None, "started_at": "2026-11-19T00:00:00Z",
                    "finished_at": "2026-11-19T00:00:20Z", "parameters": {"source": "https://example.org/"},
                    "counts": {"observed": 12, "findings": 3}, "warnings": [], "artifacts": []}, {})
    with TestClient(create_app(ws, 8972), base_url="http://127.0.0.1:8972") as client:
        page = client.get("/tools/search-traffic").text
        assert "Not connected" in page
        assert "seo-analysis google connect gsc" in page
        assert "Search Console API · Acme" in page
        assert "2026-11-01 – 2026-11-20" in page and ">7<" in page.replace(" ", "").replace("\n", "")
        assert f'href="/runs/{audit}/report"' in page
        assert "Create Excel report" in page


def test_ui_search_traffic_fetches_only_with_a_working_credential(tmp_path, monkeypatch):
    origin = "http://127.0.0.1:8972"
    ws = Workspace(tmp_path / "config", tmp_path / "data", tmp_path / "exports")
    history = History(ws)
    history.add_project("Acme")
    history.set_google_connection("Acme", "gsc", "sc-domain:example.org", "example.org")
    _vault(monkeypatch)
    with TestClient(create_app(ws, 8972), base_url=origin) as client:
        page = client.get("/tools/search-traffic", params={"project": "Acme"}).text
        assert "Connected" in page and "example.org" in page
        assert 'action="/tools/search-traffic/fetch/gsc"' in page
        assert 'action="/tools/search-traffic/inspect"' in page
        token = BeautifulSoup(page, "html.parser").select_one("input[name=token]")["value"]
        headers = {"Origin": origin}
        reply = client.post("/tools/search-traffic/fetch/gsc", headers=headers,
                            data={"token": token, "project": "Acme", "start": "2026-11-01", "end": "2026-11-10"})
        assert reply.status_code == 200 and 'role="alert"' in reply.text
        assert "Reconnect gsc to restore its credentials." in reply.text
        reply = client.post("/tools/search-traffic/disconnect/gsc", headers=headers,
                            data={"token": token, "project": "Acme"})
        assert "Disconnected Search Console for this project." in reply.text
        assert History(ws).google_connection("Acme", "gsc") is None


def test_ui_report_picker_warns_when_a_measurement_is_out_of_scope(tmp_path):
    ws = Workspace(tmp_path / "config", tmp_path / "data", tmp_path / "exports")
    History(ws).add_project("Acme")
    audit = uuid4().hex
    _saved_run(ws, {"run_id": audit, "tool_id": "seo.audit", "status": "succeeded", "project": "Acme",
                    "saved_target": None, "started_at": "2026-11-20T00:00:00Z",
                    "finished_at": "2026-11-20T00:01:00Z", "parameters": {"source": "https://example.org/"},
                    "counts": {"observed": 3}, "warnings": [], "artifacts": ["snapshot.jsonl"]},
               {"snapshot.jsonl": ""})
    pull = uuid4().hex
    _saved_run(ws, {"run_id": pull, "tool_id": "google.search-analytics", "status": "succeeded", "project": "Acme",
                    "saved_target": None, "started_at": "2026-10-15T00:00:00Z",
                    "finished_at": "2026-10-15T00:00:09Z",
                    "parameters": {"start": "2026-10-01", "end": "2026-10-15"}, "counts": {"rows": 4},
                    "warnings": [], "artifacts": ["dataset.json"]},
               {"dataset.json": json.dumps({"schema_version": 1, "source": {"kind": "gsc"}, "rows": []})})
    with TestClient(create_app(ws, 8972), base_url="http://127.0.0.1:8972") as client:
        page = client.get(f"/runs/{audit}/report").text
        assert "Check the measurement scope before joining." in page
        assert "measured before the audit, which ran on 2026-11-20" in page
        assert f'value="{pull}"' in page


def test_ui_connect_asks_for_consent_then_a_property(tmp_path, monkeypatch):
    origin = "http://127.0.0.1:8972"
    ws = Workspace(tmp_path / "config", tmp_path / "data", tmp_path / "exports")
    History(ws).add_project("Acme")
    seen = {}

    def fake_connect(self, client_file, choose):
        seen["client_file"] = client_file
        property_id = choose({"sc-domain:example.org": "example.org"})
        self.history.set_google_connection(self.project, self.service, property_id, "example.org")
        return {"property_id": property_id, "property_name": "example.org"}

    monkeypatch.setattr(google_connector.GoogleConnection, "connect", fake_connect)

    def wait_for(client, url, needle):
        text = ""
        for _ in range(150):
            text = client.get(url).text
            if needle in text:
                return text
            time.sleep(.02)
        return text

    with TestClient(create_app(ws, 8972), base_url=origin) as client:
        page = client.get("/tools/search-traffic", params={"project": "Acme"}).text
        token = BeautifulSoup(page, "html.parser").select_one("input[name=token]")["value"]
        headers = {"Origin": origin}
        started = client.post("/tools/search-traffic/connect/gsc", headers=headers,
                              data={"token": token, "project": "Acme", "client_file": "C:/client.json"})
        assert started.status_code == 200
        waiting = wait_for(client, started.url, "Choose the property to use.")
        form = BeautifulSoup(waiting, "html.parser").select_one(
            'form[action="/tools/search-traffic/connect/gsc/choose"]')
        assert form is not None and "example.org" in form.get_text()
        job = form.select_one('input[name="job"]')["value"]
        chosen = client.post(form["action"], headers=headers,
                             data={"token": token, "job": job, "property_id": "sc-domain:example.org"})
        assert chosen.status_code == 200
        assert "Connected." in wait_for(client, chosen.url, "Connected.")
        assert seen["client_file"] == "C:/client.json"
        assert History(ws).google_connection("Acme", "gsc")["property_id"] == "sc-domain:example.org"


def test_ui_search_traffic_scopes_the_connection_to_the_selected_project(tmp_path):
    ws = Workspace(tmp_path / "config", tmp_path / "data", tmp_path / "exports")
    history = History(ws)
    history.add_project("Alpha")
    history.add_project("Beta")
    history.set_google_connection("Alpha", "gsc", "sc-domain:alpha.test", "alpha.test")
    history.set_google_connection("Beta", "gsc", "sc-domain:beta.test", "beta.test")
    with TestClient(create_app(ws, 8972), base_url="http://127.0.0.1:8972") as client:
        alpha = client.get("/tools/search-traffic", params={"project": "Alpha"}).text
        beta = client.get("/tools/search-traffic", params={"project": "Beta"}).text
        assert "alpha.test" in alpha and "beta.test" not in alpha
        assert "beta.test" in beta and "alpha.test" not in beta


def _audit_pages(ws, project, rid, *, started, title):
    pages = [{"evidence_id": "page-000001", "url": "https://example.org/a", "final_url": "https://example.org/a",
              "first_status": 200, "final_status": 200, "chain": [], "effective_indexability": "indexable",
              "indexability_reason": "", "title": title, "words": 10, "depth": 0, "content_hash": "hash-" + title,
              "observed_at": "2026-11-20T00:00:00+00:00"}]
    findings = [{"category": "review", "rule": "seo.missing-title", "detail": "https://example.org/a",
                 "evidence_ids": ["page-000001"]}]
    _saved_run(ws, {"run_id": rid, "tool_id": "seo.audit", "status": "succeeded", "project": project,
                    "saved_target": None, "started_at": started, "finished_at": started,
                    "parameters": {"source": "https://example.org/"}, "counts": {"observed": 1, "findings": 1},
                    "warnings": [], "artifacts": ["findings.json", "snapshot.jsonl"]},
               {"snapshot.jsonl": "\n".join(json.dumps(page) for page in pages) + "\n",
                "findings.json": json.dumps({"schema_version": 1, "findings": findings})})
    return rid


def test_ui_ga4_rankings_keep_sessions_and_key_events_separate(tmp_path):
    ws = Workspace(tmp_path / "config", tmp_path / "data", tmp_path / "exports")
    history = History(ws)
    history.add_project("Acme")
    _saved_run(ws, {"run_id": uuid4().hex, "tool_id": "research.import", "status": "succeeded",
                    "project": "Acme", "saved_target": None, "started_at": "2026-11-20T00:00:00Z",
                    "finished_at": "2026-11-20T00:00:05Z",
                    "parameters": {"kind": "ga4", "observed": "2026-11-20"}, "counts": {"rows": 2},
                    "warnings": [], "artifacts": ["dataset.json"]},
               {"dataset.json": json.dumps({"schema_version": 1, "source": {
                   "kind": "ga4", "provider": "Export", "observed": "2026-11-20", "period_start": "2026-11-01",
                   "locale": "en-US", "skipped": 0, "capped": False},
                   "rows": [{"row": 1, "url": "https://example.org/a", "sessions": 40, "conversions": 4},
                            {"row": 2, "url": "https://example.org/b", "sessions": 20, "conversions": 2}]})})
    with TestClient(create_app(ws, 8972), base_url="http://127.0.0.1:8972") as client:
        page = client.get("/tools/search-traffic", params={"project": "Acme"}).text
        dom = BeautifulSoup(page, "html.parser")
        values = [item.get_text(" ", strip=True) for item in dom.select(".metrics span")]
        assert any("60" in value and "sessions" in value for value in values)
        assert any("6" in value and "key events" in value for value in values)   # counted, never merged
        assert "never added together" in page
        rows = [row for row in dom.select("table tr") if row.find("td")]
        cells = [[cell.get_text(strip=True) for cell in row.find_all("td")] for row in rows]
        assert ["https://example.org/a", "40", "4"] in cells


def test_ui_measurements_compare_two_periods_without_summing(tmp_path):
    ws = Workspace(tmp_path / "config", tmp_path / "data", tmp_path / "exports")
    history = History(ws)
    history.add_project("Acme")

    def gsc(clicks, impressions, observed, started, query):
        rid = uuid4().hex
        _saved_run(ws, {"run_id": rid, "tool_id": "research.import", "status": "succeeded", "project": "Acme",
                        "saved_target": None, "started_at": started, "finished_at": started,
                        "parameters": {"kind": "gsc", "observed": observed}, "counts": {"rows": 1},
                        "warnings": [], "artifacts": ["dataset.json"]},
                   {"dataset.json": json.dumps({"schema_version": 1, "source": {
                       "kind": "gsc", "observed": observed, "period_start": observed, "skipped": 0, "capped": False},
                       "rows": [{"row": 1, "query": query, "url": "https://example.org/a",
                                 "clicks": clicks, "impressions": impressions, "rank": 3.0}]})})
        return rid

    before = gsc(100, 1000, "2026-11-10", "2026-11-10T00:00:00Z", "alpha")
    now = gsc(40, 400, "2026-11-20", "2026-11-20T00:00:00Z", "beta")
    with TestClient(create_app(ws, 8972), base_url="http://127.0.0.1:8972") as client:
        page = client.get("/tools/search-traffic",
                          params={"project": "Acme", "source": now, "compare": before}).text
        dom = BeautifulSoup(page, "html.parser")
        assert "Period comparison" in dom.get_text(" ", strip=True)
        table = dom.find("h2", string="Period comparison").find_next("table")
        rows = [[cell.get_text(strip=True) for cell in row.find_all(["td", "th"])] for row in table.find_all("tr")]
        clicks = next(row for row in rows if row[0] == "Clicks")
        impressions = next(row for row in rows if row[0] == "Impressions")
        # Each side comes from its own dataset: 100 -> 40 is a fall of 60, never a total of 140.
        assert clicks[1:] == ["100", "40", "-60"]
        assert impressions[1:] == ["1000", "400", "-600"]
        assert "alpha" in page and "beta" in page


def test_ui_page_detail_counts_distinct_referrers_from_observed_pages(tmp_path):
    ws = Workspace(tmp_path / "config", tmp_path / "data", tmp_path / "exports")
    history = History(ws)
    history.add_project("Acme")
    rid = uuid4().hex

    def page(eid, url, links, depth):
        return {"url": url, "final_url": url, "first_status": 200, "final_status": 200, "chain": [],
                "effective_indexability": "indexable", "indexability_reason": "", "title": url, "h1": "",
                "meta": "", "canonicals_html": [], "words": 5, "depth": depth, "content_hash": "h" + eid,
                "evidence_id": eid, "observed_at": "2026-11-22T00:00:00+00:00", "markup": {"links": links}}

    pages = [page("page-000001", "https://example.org/",
                  ["https://example.org/a", "https://example.org/a", "https://external.test/x",
                   "https://example.org/b"], 0),
             page("page-000002", "https://example.org/a", ["https://example.org/b"], 1),
             page("page-000003", "https://example.org/b", [], 2)]
    _saved_run(ws, {"run_id": rid, "tool_id": "seo.audit", "status": "succeeded", "project": "Acme",
                    "saved_target": None, "started_at": "2026-11-22T00:00:00Z",
                    "finished_at": "2026-11-22T00:00:30Z", "parameters": {"source": "https://example.org/"},
                    "counts": {"observed": 3, "discovered": 40}, "warnings": [],
                    "artifacts": ["findings.json", "snapshot.jsonl"]},
               {"snapshot.jsonl": "\n".join(json.dumps(item) for item in pages) + "\n",
                "findings.json": json.dumps({"schema_version": 1, "findings": []})})
    with TestClient(create_app(ws, 8972), base_url="http://127.0.0.1:8972") as client:
        first = client.get(f"/runs/{rid}/page", params={"url": "https://example.org/a"}).text
        # The homepage links to /a twice; one referring page is still one referrer.
        assert "1 distinct referring page(s)" in first
        assert "https://example.org/b" in first
        assert "external.test" not in first          # only observed internal links are listed
        second = client.get(f"/runs/{rid}/page", params={"url": "https://example.org/b"}).text
        assert "2 distinct referring page(s)" in second
        assert "No observed internal destination was recorded" in second
        assert "observed only part of the site" in second   # a partial crawl carries its sample scope


def test_ui_home_worklist_orders_undecided_findings_and_honours_manual_priority(tmp_path):
    origin = "http://127.0.0.1:8972"
    ws = Workspace(tmp_path / "config", tmp_path / "data", tmp_path / "exports")
    history = History(ws)
    history.add_project("Acme")
    rid = uuid4().hex
    findings = [{"category": "error", "rule": "crawl.server_error", "detail": "https://example.org/a (500)",
                 "evidence_ids": ["page-000001"], "urls": ["https://example.org/a"]},
                {"category": "review", "rule": "seo.missing-meta", "detail": "https://example.org/a",
                 "evidence_ids": ["page-000001"], "urls": ["https://example.org/a"]}]
    _saved_run(ws, {"run_id": rid, "tool_id": "seo.audit", "status": "succeeded", "project": "Acme",
                    "saved_target": None, "started_at": "2026-11-22T00:00:00Z",
                    "finished_at": "2026-11-22T00:00:30Z", "parameters": {"source": "https://example.org/"},
                    "counts": {"observed": 1, "findings": 2}, "warnings": [],
                    "artifacts": ["findings.json", "snapshot.jsonl"]},
               {"snapshot.jsonl": json.dumps({"url": "https://example.org/a", "final_url": "https://example.org/a",
                                              "first_status": 200, "final_status": 200, "chain": [],
                                              "effective_indexability": "indexable", "indexability_reason": "",
                                              "title": "A", "h1": "", "meta": "", "canonicals_html": [],
                                              "words": 5, "depth": 0, "content_hash": "h",
                                              "evidence_id": "page-000001",
                                              "observed_at": "2026-11-22T00:00:00+00:00", "markup": {}}) + "\n",
                "findings.json": json.dumps({"schema_version": 1, "findings": findings})})

    def worklist_rows(html):
        dom = BeautifulSoup(html, "html.parser")
        return [row.get_text(" ", strip=True) for row in dom.find_all("tr") if "page(s) affected" in row.get_text()]

    with TestClient(create_app(ws, 8972), base_url=origin) as client:
        first = worklist_rows(client.get("/", params={"project": "Acme"}).text)
        assert len(first) == 2
        assert "Server error (5xx)" in first[0]            # error-level ranks above review-level
        assert "traffic unknown" in first[0]               # and says so rather than showing zero
        token = BeautifulSoup(client.get("/", params={"project": "Acme"}).text, "html.parser").select_one(
            "input[name=token]")["value"]
        client.post("/home/priority", headers={"Origin": origin},
                    data={"token": token, "project": "Acme", "rule": "seo.missing-meta",
                          "page_key": "https://example.org/a", "priority": 5})
        second = worklist_rows(client.get("/", params={"project": "Acme"}).text)
        assert "Missing meta description" in second[0]     # the manual priority overrides severity
        # A finding that carries a decision leaves the worklist.
        History(ws).save_finding_review("Acme", "crawl.server_error", "https://example.org/a",
                                        status="reviewed", note="known", fingerprint="fp")
        third = worklist_rows(client.get("/", params={"project": "Acme"}).text)
        assert len(third) == 1 and "Server error (5xx)" not in third[0]


def test_ui_connections_separate_configured_authorized_and_retrieved(tmp_path):
    ws = Workspace(tmp_path / "config", tmp_path / "data", tmp_path / "exports")
    history = History(ws)
    history.add_project("Acme")
    with TestClient(create_app(ws, 8972), base_url="http://127.0.0.1:8972") as client:
        page = client.get("/tools/search-traffic", params={"project": "Acme"}).text
        assert "Connections" in page
        assert page.count("Not yet") >= 3              # nothing retrieved for any service
        assert "Yes · " not in page                    # and no property is configured either
    # A chosen property is configuration only; it proves nothing about consent.
    history.set_google_connection("Acme", "gsc", "sc-domain:example.org", "example.org")
    _saved_run(ws, {"run_id": uuid4().hex, "tool_id": "research.import", "status": "succeeded",
                    "project": "Acme", "saved_target": None, "started_at": "2026-11-20T00:00:00Z",
                    "finished_at": "2026-11-20T00:00:05Z",
                    "parameters": {"kind": "gsc", "observed": "2026-11-20"}, "counts": {"rows": 1},
                    "warnings": [], "artifacts": ["dataset.json"]},
               {"dataset.json": json.dumps({"schema_version": 1,
                                            "source": {"kind": "gsc", "observed": "2026-11-20"},
                                            "rows": [{"row": 1, "clicks": 1, "impressions": 2}]})})
    with TestClient(create_app(ws, 8972), base_url="http://127.0.0.1:8972") as client:
        page = BeautifulSoup(client.get("/tools/search-traffic", params={"project": "Acme"}).text, "html.parser")
        text = page.get_text(" ", strip=True)
        assert "example.org" in text                   # configured
        assert "No credential found in the OS store" in text   # but not authorized
        assert "2026-11-20" in text                    # and data has been retrieved


def test_ui_suggestions_offer_disputable_cards_and_keep_decisions(tmp_path):
    origin = "http://127.0.0.1:8972"
    ws = Workspace(tmp_path / "config", tmp_path / "data", tmp_path / "exports")
    History(ws).add_project("Acme")
    rid = uuid4().hex
    checks = {"schema_version": 1, "rows": [
        {"check": "broken-links", "url": "https://example.org/a", "evidence": "page-000001",
         "observation": "observed-http-error", "value": 404, "target": "https://example.org/gone"},
        {"check": "links", "url": "https://example.org/a", "evidence": "page-000001",
         "observation": "unobserved", "value": "", "target": "https://example.org/never-fetched"}]}
    findings = {"schema_version": 1, "findings": [
        {"category": "warning", "rule": "seo.noindex", "detail": "meta robots noindex",
         "evidence_ids": ["page-000002"], "urls": ["https://example.org/private"]}]}
    _saved_run(ws, {"run_id": rid, "tool_id": "seo.audit", "status": "succeeded", "project": "Acme",
                    "saved_target": None, "started_at": "2026-11-22T00:00:00Z",
                    "finished_at": "2026-11-22T00:00:30Z", "parameters": {"source": "https://example.org/"},
                    "counts": {"observed": 2, "findings": 1}, "warnings": [],
                    "artifacts": ["findings.json", "snapshot.jsonl", "checks.json"]},
               {"snapshot.jsonl": json.dumps({"url": "https://example.org/a", "final_url": "https://example.org/a",
                                              "first_status": 200, "final_status": 200, "chain": [],
                                              "effective_indexability": "indexable", "indexability_reason": "",
                                              "title": "A", "h1": "", "meta": "", "canonicals_html": [],
                                              "words": 5, "depth": 0, "content_hash": "h",
                                              "evidence_id": "page-000001",
                                              "observed_at": "2026-11-22T00:00:00+00:00", "markup": {}}) + "\n",
                "findings.json": json.dumps(findings), "checks.json": json.dumps(checks)})
    with TestClient(create_app(ws, 8972), base_url=origin) as client:
        page = client.get(f"/runs/{rid}", params={"tab": "suggestions"}).text
        assert "Broken internal link" in page and "Noindex needs confirmation" in page
        assert "never-fetched" not in page          # an unobserved destination is never a confirmed 404
        assert "Uncertainty." in page and "Next check." in page
        token = BeautifulSoup(page, "html.parser").select_one("input[name=token]")["value"]
        decided = client.post(f"/runs/{rid}/suggestions/decide", headers={"Origin": origin}, follow_redirects=True,
                              data={"token": token, "rid": rid, "rule": "seo.noindex",
                                    "page_key": "https://example.org/private", "action": "intentional",
                                    "note": "deliberate: internal tool page", "fingerprint": "stale-fingerprint"})
        assert decided.status_code == 200
        assert "Intentional: deliberate: internal tool page" in decided.text   # the answer is kept verbatim
        assert "evidence changed" in decided.text                          # evidence no longer matches the decision


def test_ui_page_detail_joins_queries_only_from_joint_rows(tmp_path):
    ws = Workspace(tmp_path / "config", tmp_path / "data", tmp_path / "exports")
    history = History(ws)

    def audit(project):
        rid = uuid4().hex
        pages = [{"url": "https://example.org/a", "final_url": "https://example.org/a", "first_status": 200,
                  "final_status": 200, "chain": [], "effective_indexability": "indexable",
                  "indexability_reason": "", "title": "A", "h1": "", "meta": "", "canonicals_html": [],
                  "words": 5, "depth": 0, "content_hash": "ha", "evidence_id": "page-000001",
                  "observed_at": "2026-11-20T00:00:00+00:00", "markup": {}}]
        _saved_run(ws, {"run_id": rid, "tool_id": "seo.audit", "status": "succeeded", "project": project,
                        "saved_target": None, "started_at": "2026-11-20T00:00:00Z",
                        "finished_at": "2026-11-20T00:00:30Z", "parameters": {"source": "https://example.org/"},
                        "counts": {"observed": 1}, "warnings": [],
                        "artifacts": ["findings.json", "snapshot.jsonl"]},
                   {"snapshot.jsonl": "\n".join(json.dumps(page) for page in pages) + "\n",
                    "findings.json": json.dumps({"schema_version": 1, "findings": []})})
        return rid

    def dataset(project, rows):
        _saved_run(ws, {"run_id": uuid4().hex, "tool_id": "research.import", "status": "succeeded",
                        "project": project, "saved_target": None, "started_at": "2026-11-20T00:00:00Z",
                        "finished_at": "2026-11-20T00:00:05Z",
                        "parameters": {"kind": "gsc", "observed": "2026-11-20"}, "counts": {"rows": len(rows)},
                        "warnings": [], "artifacts": ["dataset.json"]},
                   {"dataset.json": json.dumps({"schema_version": 1, "source": {
                       "kind": "gsc", "observed": "2026-11-20", "period_start": "2026-11-01",
                       "skipped": 0, "capped": False}, "rows": rows})})

    history.add_project("Joint")
    joint_audit = audit("Joint")
    dataset("Joint", [{"row": 1, "url": "https://example.org/a", "query": "alpha", "clicks": 10,
                       "impressions": 100, "rank": 3.0},
                      {"row": 2, "url": "https://example.org/a", "query": "beta", "clicks": 5,
                       "impressions": 50, "rank": 5.0},
                      {"row": 3, "url": "https://example.org/b", "query": "alpha", "clicks": 7,
                       "impressions": 70, "rank": 2.0}])
    history.add_project("Flat")
    flat_audit = audit("Flat")
    dataset("Flat", [{"row": 1, "url": "https://example.org/a", "clicks": 10, "impressions": 100}])
    with TestClient(create_app(ws, 8972), base_url="http://127.0.0.1:8972") as client:
        page = BeautifulSoup(client.get(f"/runs/{joint_audit}/page",
                                        params={"url": "https://example.org/a"}).text, "html.parser")
        assert "Queries this page earned" in page.get_text(" ", strip=True)
        rows = [[cell.get_text(strip=True) for cell in row.find_all("td")]
                for row in page.find_all("tr") if row.find("td")]
        # Only rows for this page are joined: alpha shows 10 here, not 17 with page b's row.
        assert ["alpha", "10", "100", "3.0"] in rows
        assert ["beta", "5", "50", "5.0"] in rows
        assert not any(row[0] == "alpha" and row[1] == "17" for row in rows)
        flat = client.get(f"/runs/{flat_audit}/page", params={"url": "https://example.org/a"}).text
        assert "carry no query dimension" in flat


def test_ui_measurements_choose_one_source_and_show_on_page_detail(tmp_path):
    ws = Workspace(tmp_path / "config", tmp_path / "data", tmp_path / "exports")
    history = History(ws)
    history.add_project("Acme")

    def gsc(clicks, observed, started):
        rid = uuid4().hex
        _saved_run(ws, {"run_id": rid, "tool_id": "research.import", "status": "succeeded", "project": "Acme",
                        "saved_target": None, "started_at": started, "finished_at": started,
                        "parameters": {"kind": "gsc", "observed": observed}, "counts": {"rows": 1},
                        "warnings": [], "artifacts": ["dataset.json"]},
                   {"dataset.json": json.dumps({"schema_version": 1, "source": {
                       "kind": "gsc", "provider": "Export", "observed": observed, "period_start": observed,
                       "locale": "en-US", "device": "", "skipped": 0, "capped": False},
                       "rows": [{"row": 1, "url": "https://example.org/a", "clicks": clicks,
                                 "impressions": clicks * 10, "rank": 3.0}]})})
        return rid

    older = gsc(100, "2026-11-20", "2026-11-20T00:00:00Z")
    gsc(10, "2026-11-25", "2026-11-25T00:00:00Z")
    audit = uuid4().hex
    _saved_run(ws, {"run_id": audit, "tool_id": "seo.audit", "status": "succeeded", "project": "Acme",
                    "saved_target": None, "started_at": "2026-11-25T00:00:00Z",
                    "finished_at": "2026-11-25T00:00:30Z", "parameters": {"source": "https://example.org/"},
                    "counts": {"observed": 1}, "warnings": [],
                    "artifacts": ["findings.json", "snapshot.jsonl"]},
               {"snapshot.jsonl": json.dumps({"url": "https://example.org/a", "final_url": "https://example.org/a",
                                              "first_status": 200, "final_status": 200, "chain": [],
                                              "effective_indexability": "indexable", "indexability_reason": "",
                                              "title": "A", "h1": "", "meta": "", "canonicals_html": [],
                                              "words": 5, "depth": 0, "content_hash": "h",
                                              "evidence_id": "page-000001",
                                              "observed_at": "2026-11-25T00:00:00+00:00",
                                              "markup": {}}) + "\n",
                "findings.json": json.dumps({"schema_version": 1, "findings": []})})
    with TestClient(create_app(ws, 8972), base_url="http://127.0.0.1:8972") as client:
        def metric_values(html):
            dom = BeautifulSoup(html, "html.parser")
            return [item.get_text(" ", strip=True) for item in dom.select(".metrics span")]

        default = metric_values(client.get("/tools/search-traffic", params={"project": "Acme"}).text)
        assert any("10" in value and "clicks" in value for value in default)      # newest dataset
        chosen = metric_values(client.get("/tools/search-traffic",
                                          params={"project": "Acme", "source": older}).text)
        assert any("100" in value and "clicks" in value for value in chosen)     # explicitly chosen
        page = client.get(f"/runs/{audit}/page", params={"url": "https://example.org/a"}).text
        assert "100 clicks" not in page and "10 clicks" not in page              # neither summed nor doubled
        assert "2026-11-25" in page and ">10<" in page.replace(" ", "")


def test_ui_search_traffic_shows_totals_trend_and_rankings(tmp_path):
    ws = Workspace(tmp_path / "config", tmp_path / "data", tmp_path / "exports")
    history = History(ws)
    history.add_project("Acme")
    history.add_project("Empty")
    rows = [{"row": 1, "date": "2026-11-01", "query": "alpha", "url": "https://example.org/a",
             "clicks": 10, "impressions": 100, "rank": 3.5},
            {"row": 2, "date": "2026-11-01", "query": "beta", "url": "https://example.org/b",
             "clicks": 5, "impressions": 50, "rank": 6.5},
            {"row": 3, "date": "2026-11-02", "query": "alpha", "url": "https://example.org/a",
             "clicks": 5, "impressions": 50, "rank": 4.0}]
    _saved_run(ws, {"run_id": uuid4().hex, "tool_id": "research.import", "status": "succeeded",
                    "project": "Acme", "saved_target": None, "started_at": "2026-11-02T00:00:00Z",
                    "finished_at": "2026-11-02T00:00:05Z",
                    "parameters": {"kind": "gsc", "observed": "2026-11-02", "locale": "en-US"},
                    "counts": {"rows": 3}, "warnings": [], "artifacts": ["dataset.json"]},
               {"dataset.json": json.dumps({"schema_version": 1, "source": {
                   "kind": "gsc", "provider": "Search Console", "observed": "2026-11-02",
                   "period_start": "2026-11-01", "locale": "en-US", "device": "", "skipped": 0, "capped": False},
                   "rows": rows})})
    with TestClient(create_app(ws, 8972), base_url="http://127.0.0.1:8972") as client:
        dom = BeautifulSoup(client.get("/tools/search-traffic", params={"project": "Acme"}).text, "html.parser")
        values = [item.get_text(" ", strip=True) for item in dom.select(".metrics span")]
        assert any("20" in value and "clicks" in value for value in values)
        assert any("200" in value and "impressions" in value for value in values)
        assert any("10.0%" in value for value in values)          # 20 clicks / 200 impressions
        assert any("4.4" in value for value in values)            # impression-weighted mean, 4.375
        assert dom.select_one(".chart") is not None
        assert "2026-11-01 to 2026-11-02" in dom.get_text(" ", strip=True)
        assert dom.find("td", string="alpha") is not None and dom.find("td", string="beta") is not None
        assert dom.find("td", string="https://example.org/a") is not None
        # A project with no measurement says so instead of showing zeros.
        empty = client.get("/tools/search-traffic", params={"project": "Empty"}).text
        assert "No Search Console measurement is saved for this project yet" in empty


def test_ui_research_picker_states_what_each_source_can_answer(tmp_path):
    ws = Workspace(tmp_path / "config", tmp_path / "data", tmp_path / "exports")
    rid = uuid4().hex
    _saved_run(ws, {"run_id": rid, "tool_id": "research.import", "status": "succeeded", "project": None,
                    "saved_target": None, "started_at": "2026-11-20T00:00:00Z",
                    "finished_at": "2026-11-20T00:00:05Z",
                    "parameters": {"kind": "serp", "filename": "rankings.csv", "observed": "2026-11-20"},
                    "counts": {"rows": 12}, "warnings": [], "artifacts": ["dataset.json"]},
               {"dataset.json": json.dumps({"schema_version": 1, "source": {"kind": "serp"},
                                            "rows": [{"query": "x"}]})})
    with TestClient(create_app(ws, 8972), base_url="http://127.0.0.1:8972") as client:
        page = client.get("/tools/research").text
        assert "Keyword overlap and competitor gaps" in page
        assert "not proof that a site never ranks" in page
        assert "Search results (SERP)" in page and "12 rows" in page


def test_ui_research_report_warns_when_search_samples_are_not_comparable(tmp_path):
    ws = Workspace(tmp_path / "config", tmp_path / "data", tmp_path / "exports")
    base = {"owned_host": "mine.test",
            "keywords": [{"query": "alpha", "state": "shared", "domains": ["mine.test"], "observations": []}],
            "competitors": [{"host": "rival.test", "observed_queries": 1, "shared_with_owned": 0,
                             "only_in_owned_sample": [], "only_in_competitor_sample": ["delta"]}]}
    mixed = base | {"sources": {
        "a": {"kind": "serp", "provider": "Brave", "locale": "en-US", "device": "desktop"},
        "b": {"kind": "serp", "provider": "Brave", "locale": "en-US", "device": "mobile"}}}
    same = base | {"sources": {
        "a": {"kind": "serp", "provider": "Brave", "locale": "en-US", "device": "desktop"},
        "b": {"kind": "serp", "provider": "Brave", "locale": "en-US", "device": "desktop"}}}

    def research_run(report):
        rid = uuid4().hex
        _saved_run(ws, {"run_id": rid, "tool_id": "research.opportunities", "status": "succeeded", "project": None,
                        "saved_target": None, "started_at": "2026-11-20T00:00:00Z",
                        "finished_at": "2026-11-20T00:00:09Z", "parameters": {},
                        "counts": {"keywords": 1}, "warnings": [], "artifacts": ["research.json"]},
                   {"research.json": json.dumps(report)})
        return rid

    with TestClient(create_app(ws, 8972), base_url="http://127.0.0.1:8972") as client:
        assert "Samples are not comparable." in client.get(f"/runs/{research_run(mixed)}").text
        assert "Samples are not comparable." not in client.get(f"/runs/{research_run(same)}").text


def test_ui_question_outline_expands_a_seed_and_exports_the_branch(tmp_path):
    ws = Workspace(tmp_path / "config", tmp_path / "data", tmp_path / "exports")
    rows = [
        {"row": 1, "seed": "insurance", "parent": "insurance", "child": "how"},
        {"row": 2, "seed": "insurance", "parent": "how", "child": "documents"},
        {"row": 3, "seed": "insurance", "parent": "how", "child": "cost"},
        {"row": 4, "seed": "insurance", "parent": "cost", "child": "documents"},
        {"row": 5, "seed": "insurance", "parent": "documents", "child": "how"},
    ]
    rid = uuid4().hex
    _saved_run(ws, {"run_id": rid, "tool_id": "research.import", "status": "succeeded", "project": None,
                    "saved_target": None, "started_at": "2026-11-20T00:00:00Z",
                    "finished_at": "2026-11-20T00:00:05Z",
                    "parameters": {"kind": "questions", "provider": "AlsoAsked", "observed": "2026-11-20",
                                   "locale": "fa-IR"},
                    "counts": {"rows": len(rows)}, "warnings": [], "artifacts": ["dataset.json"]},
               {"dataset.json": json.dumps({"schema_version": 1, "source": {
                   "kind": "questions", "provider": "AlsoAsked", "observed": "2026-11-20", "locale": "fa-IR"},
                   "rows": rows})})
    with TestClient(create_app(ws, 8972), base_url="http://127.0.0.1:8972") as client:
        picker = client.get("/tools/research/questions", params={"dataset": rid}).text
        assert "Choose a seed" in picker and "insurance" in picker
        page = client.get("/tools/research/questions",
                          params={"dataset": rid, "seed": "insurance", "limit": 1}).text
        assert 'dir="auto"' in page and "cycle" in page
        assert f'href="/runs/{rid}/dataset/1"' in page
        assert "Show 1 more" in page
        export = client.get("/tools/research/questions",
                           params={"dataset": rid, "seed": "insurance", "limit": 10, "export": 1})
        assert export.status_code == 200 and export.text.startswith("\ufeff")
        assert "insurance,how,1" in export.text


def test_ui_brief_marks_a_source_whose_run_has_gone(tmp_path):
    origin = "http://127.0.0.1:8972"
    ws = Workspace(tmp_path / "config", tmp_path / "data", tmp_path / "exports")
    History(ws).add_project("Acme")
    rid = uuid4().hex
    _saved_run(ws, {"run_id": rid, "tool_id": "research.import", "status": "succeeded", "project": "Acme",
                    "saved_target": None, "started_at": "2026-11-20T00:00:00Z",
                    "finished_at": "2026-11-20T00:00:05Z",
                    "parameters": {"kind": "serp", "provider": "Export", "observed": "2026-11-20"},
                    "counts": {"rows": 1}, "warnings": [], "artifacts": ["dataset.json"]},
               {"dataset.json": json.dumps({"schema_version": 1,
                                            "source": {"kind": "serp", "observed": "2026-11-20"},
                                            "rows": [{"row": 1, "query": "delta", "url": "https://mine.test/a"}]})})
    with TestClient(create_app(ws, 8972), base_url=origin) as client:
        headers = {"Origin": origin}
        token = BeautifulSoup(client.get("/brief").text, "html.parser").select_one("input[name=token]")["value"]
        client.post("/brief/add", headers=headers,
                    data={"token": token, "project": "Acme", "query": "delta", "source_run": rid})
        assert "Source 1" in client.get("/brief", params={"project": "Acme"}).text
        # The run is gone (deleted or cleaned), but the human decision stays readable.
        with History(ws).transaction() as db:
            db.execute("DELETE FROM evidence WHERE run_id=?", (rid,))
            db.execute("DELETE FROM artifacts WHERE run_id=?", (rid,))
            db.execute("DELETE FROM runs WHERE id=?", (rid,))
        page = client.get("/brief", params={"project": "Acme"}).text
        assert "delta" in page and "unavailable" in page


def test_ui_brief_keeps_the_decision_and_every_source(tmp_path):
    origin = "http://127.0.0.1:8972"
    ws = Workspace(tmp_path / "config", tmp_path / "data", tmp_path / "exports")
    History(ws).add_project("Acme")

    def source_run(query):
        rid = uuid4().hex
        _saved_run(ws, {"run_id": rid, "tool_id": "research.import", "status": "succeeded", "project": "Acme",
                        "saved_target": None, "started_at": "2026-11-20T00:00:00Z",
                        "finished_at": "2026-11-20T00:00:05Z",
                        "parameters": {"kind": "serp", "provider": "Export", "observed": "2026-11-20",
                                       "locale": "en-US", "device": "desktop"},
                        "counts": {"rows": 1}, "warnings": [], "artifacts": ["dataset.json"]},
                   {"dataset.json": json.dumps({"schema_version": 1, "source": {
                       "kind": "serp", "provider": "Export", "observed": "2026-11-20",
                       "locale": "en-US", "device": "desktop", "skipped": 0, "capped": False},
                       "rows": [{"row": 1, "query": query, "url": "https://mine.test/a", "rank": 1}]})})
        return rid

    first, second = source_run("delta"), source_run("delta")
    with TestClient(create_app(ws, 8972), base_url=origin) as client:
        headers = {"Origin": origin}
        token = BeautifulSoup(client.get("/brief").text, "html.parser").select_one("input[name=token]")["value"]
        for run_id, row_ref in ((first, "3"), (second, "9")):
            client.post("/brief/add", headers=headers,
                        data={"token": token, "project": "Acme", "query": "delta",
                              "source_run": run_id, "row": row_ref})
        items = History(ws).brief_items("Acme")
        assert len(items) == 1
        assert len(History(ws).brief_sources("Acme", "delta")) == 2
        # Editing the note is a separate action and does not disturb the collected sources.
        client.post("/brief/note", headers=headers,
                    data={"token": token, "project": "Acme", "query": "delta", "note": "human decision"})
        assert History(ws).brief_items("Acme")[0]["note"] == "human decision"
        # Collecting again must not overwrite that decision.
        client.post("/brief/add", headers=headers,
                    data={"token": token, "project": "Acme", "query": "delta", "source_run": first, "row": "3"})
        assert History(ws).brief_items("Acme")[0]["note"] == "human decision"
    # A restart still shows one item, its note and both sources.
    with TestClient(create_app(ws, 8972), base_url=origin) as client:
        page = client.get("/brief", params={"project": "Acme"}).text
        assert "human decision" in page and page.count("Source ") >= 2
        token = BeautifulSoup(page, "html.parser").select_one("input[name=token]")["value"]
        client.post("/brief/remove-source", headers={"Origin": origin},
                    data={"token": token, "project": "Acme", "query": "delta",
                          "run_id": first, "row_ref": "3"})
    assert len(History(ws).brief_sources("Acme", "delta")) == 1
    assert History(ws).brief_items("Acme")[0]["note"] == "human decision"


def test_ui_brief_collects_a_query_from_a_gap_row_and_keeps_one_row_per_query(tmp_path):
    origin = "http://127.0.0.1:8972"
    ws = Workspace(tmp_path / "config", tmp_path / "data", tmp_path / "exports")
    History(ws).add_project("Acme")
    rid = uuid4().hex
    report = {"owned_host": "mine.test", "keywords": [{"query": "alpha", "state": "shared",
                                                      "domains": ["mine.test"], "observations": []}],
              "competitors": [{"host": "rival.test", "observed_queries": 1, "shared_with_owned": 0,
                               "only_in_owned_sample": ["alpha"], "only_in_competitor_sample": ["delta"]}],
              "sources": {"a": {"kind": "serp", "provider": "Brave", "locale": "en-US", "device": "desktop"}}}
    _saved_run(ws, {"run_id": rid, "tool_id": "research.opportunities", "status": "succeeded", "project": None,
                    "saved_target": None, "started_at": "2026-11-20T00:00:00Z",
                    "finished_at": "2026-11-20T00:00:09Z", "parameters": {}, "counts": {"keywords": 1},
                    "warnings": [], "artifacts": ["research.json"]},
               {"research.json": json.dumps(report)})
    with TestClient(create_app(ws, 8972), base_url=origin) as client:
        assert "/brief/add" in client.get(f"/runs/{rid}", params={"category": "competitors"}).text
        token = BeautifulSoup(client.get("/brief").text, "html.parser").select_one("input[name=token]")["value"]
        headers = {"Origin": origin}
        client.post("/brief/add", headers=headers,
                    data={"token": token, "project": "Acme", "query": "delta", "source_run": rid})
        brief = client.get("/brief", params={"project": "Acme"}).text
        assert "delta" in brief and "Source 1" in brief
        client.post("/brief/note", headers=headers,
                    data={"token": token, "project": "Acme", "query": "delta", "note": "priority"})
        items = History(ws).brief_items("Acme")
        assert len(items) == 1 and items[0]["note"] == "priority"
        client.post("/brief/remove", headers=headers, data={"token": token, "project": "Acme", "query": "delta"})
        assert History(ws).brief_items("Acme") == []
    remove_saved_data(History(ws), "workspace")
    assert History(ws).brief_items("Acme") == []


def test_ui_question_outline_compares_two_captures_and_offers_the_brief(tmp_path):
    ws = Workspace(tmp_path / "config", tmp_path / "data", tmp_path / "exports")
    History(ws).add_project("Acme")

    def capture(rows, observed):
        rid = uuid4().hex
        _saved_run(ws, {"run_id": rid, "tool_id": "research.import", "status": "succeeded", "project": None,
                        "saved_target": None, "started_at": observed + "T00:00:00Z",
                        "finished_at": observed + "T00:00:05Z",
                        "parameters": {"kind": "questions", "observed": observed}, "counts": {"rows": len(rows)},
                        "warnings": [], "artifacts": ["dataset.json"]},
                   {"dataset.json": json.dumps({"schema_version": 1,
                                                "source": {"kind": "questions", "observed": observed},
                                                "rows": rows})})
        return rid

    earlier = capture([{"row": 1, "parent": "insurance", "child": "how"},
                       {"row": 2, "parent": "how", "child": "retired question"}], "2026-10-01")
    later = capture([{"row": 1, "parent": "insurance", "child": "how"},
                     {"row": 2, "parent": "how", "child": "fresh question"}], "2026-11-20")
    with TestClient(create_app(ws, 8972), base_url="http://127.0.0.1:8972") as client:
        page = client.get("/tools/research/questions",
                          params={"dataset": later, "seed": "insurance", "compare": earlier}).text
        assert "Comparing" in page and "2026-10-01" in page and "2026-11-20" in page
        assert "No longer observed" in page and "retired question" in page
        assert 'action="/brief/add"' in page


def _target_audit(ws, project, target, rid, started, title):
    pages = [{"evidence_id": "page-000001", "url": "https://example.org/a", "final_url": "https://example.org/a",
              "first_status": 200, "final_status": 200, "chain": [], "effective_indexability": "indexable",
              "indexability_reason": "", "title": title, "words": 5, "depth": 0, "content_hash": "h-" + title,
              "observed_at": started, "markup": {}}]
    findings = [{"category": "review", "rule": "seo.missing-title", "detail": "https://example.org/a",
                 "evidence_ids": ["page-000001"], "urls": ["https://example.org/a"]}]
    _saved_run(ws, {"run_id": rid, "tool_id": "seo.audit", "status": "succeeded", "project": project,
                    "saved_target": target, "started_at": started, "finished_at": started,
                    "parameters": {"source": "https://example.org/", "kind": "website"},
                    "counts": {"observed": 1, "findings": 1}, "warnings": [],
                    "artifacts": ["findings.json", "snapshot.jsonl"]},
               {"snapshot.jsonl": "\n".join(json.dumps(page) for page in pages) + "\n",
                "findings.json": json.dumps({"schema_version": 1, "findings": findings})})


def test_ui_old_bookmarks_and_indexability_filters(tmp_path):
    ws = Workspace(tmp_path / "config", tmp_path / "data", tmp_path / "exports")
    pages = []
    for index in range(1, 36):
        page = {"evidence_id": f"page-{index:06d}", "url": f"https://example.org/page-{index:02d}",
                "final_url": f"https://example.org/page-{index:02d}", "first_status": 200, "final_status": 200,
                "chain": [], "effective_indexability": "indexable", "indexability_reason": "",
                "title": f"Page {index}", "words": 5, "depth": 0, "content_hash": f"h{index}",
                "observed_at": "2026-11-22T00:00:00+00:00"}
        if index == 30:
            page.update(effective_indexability="not_indexable_status", final_status=404,
                        indexability_reason="HTTP status 404")
        if index == 31:
            page.update(effective_indexability="unknown", indexability_reason="page was not fetched")
        pages.append(page)
    rid = uuid4().hex
    findings = [{"category": "review", "rule": "seo.missing-title", "detail": "https://example.org/page-30",
                 "evidence_ids": ["page-000030"], "urls": ["https://example.org/page-30"]}]
    _saved_run(ws, {"run_id": rid, "tool_id": "seo.audit", "status": "succeeded", "project": None,
                    "saved_target": None, "started_at": "2026-11-22T00:00:00Z",
                    "finished_at": "2026-11-22T00:00:30Z", "parameters": {"source": "https://example.org/"},
                    "counts": {"observed": 35, "findings": 1}, "warnings": [],
                    "artifacts": ["findings.json", "snapshot.jsonl"]},
               {"snapshot.jsonl": "\n".join(json.dumps(page) for page in pages) + "\n",
                "findings.json": json.dumps({"schema_version": 1, "findings": findings})})
    with TestClient(create_app(ws, 8972), base_url="http://127.0.0.1:8972") as client:
        base = f"/runs/{rid}"
        # An old page-two bookmark opens the page table at page two.
        assert "31–35 of 35" in client.get(base, params={"page": 2}).text
        # The old evidence-page bookmark pointed at the same list.
        assert "31–35 of 35" in client.get(base, params={"evidence_page": 2}).text
        # An old findings search still filters findings.
        found = client.get(base, params={"q": "missing"}).text
        assert "Findings" in found and "Missing title" in found
        # A known HTTP-status exclusion is distinct from an unknown verdict.
        excluded = client.get(base, params={"tab": "pages", "indexability": "excluded"}).text
        assert "/page-30" in excluded and "/page-01" not in excluded
        unknown = client.get(base, params={"tab": "pages", "indexability": "unknown"}).text
        assert "/page-31" in unknown and "/page-30" not in unknown
        # The filtered spreadsheet carries the same distinction.
        csv_text = client.get(base + "/pages.csv", params={"indexability": "excluded"}).text
        assert "page-30" in csv_text and "page-01" not in csv_text


def test_ui_recent_changes_are_recoverable_from_saved_data(tmp_path):
    ws = Workspace(tmp_path / "config", tmp_path / "data", tmp_path / "exports")
    origin = "http://127.0.0.1:8972"
    with TestClient(create_app(ws, 8972), base_url=origin) as client:
        page = client.get("/history/data")
        token = BeautifulSoup(page.text, "html.parser").select_one("input[name=token]")["value"]
        assert 'action="/history/data/reindex"' in page.text
        reply = client.post("/history/data/reindex", headers={"Origin": origin}, data={"token": token})
        assert reply.status_code == 200 and "Recovered" in reply.text


def test_ui_persian_question_fixture_imports_and_expands(tmp_path):
    origin = "http://127.0.0.1:8972"
    ws = Workspace(tmp_path / "config", tmp_path / "data", tmp_path / "exports")
    History(ws).add_project("Acme")
    rows = [["بیمه", "بیمه", "پرسش الف"],
            ["بیمه", "بیمه", "پرسش دیگر"],
            ["بیمه", "بیمه", "پرسش گسترده"],
            ["بیمه", "پرسش الف", "پرسش مشترک"],
            ["بیمه", "پرسش دیگر", "پرسش مشترک"],
            ["بیمه", "پرسش مشترک", "پرسش الف"],
            ["بیمه", "پرسش گسترده", "فرزند 1"]]
    rows += [["بیمه", "پرسش گسترده", f"فرزند {index}"] for index in range(2, 56)]
    sheet = "seed,parent,child\n" + "\n".join(",".join(row) for row in rows) + "\n"
    with TestClient(create_app(ws, 8972), base_url=origin) as client:
        token = BeautifulSoup(client.get("/tools/research").text, "html.parser").select_one(
            "input[name=token]")["value"]
        imported = client.post("/tools/research/import", headers={"Origin": origin},
                               data={"token": token, "kind": "questions", "provider": "نمونه",
                                     "observed": "2026-11-20", "locale": "fa-IR", "project": "Acme"},
                               files={"file": ("پرسش.csv", sheet.encode("utf-8"), "text/csv")})
        assert imported.status_code == 200
        dataset = imported.url.params.get("added")
        assert dataset, imported.url
        picker = client.get("/tools/research/questions", params={"dataset": dataset, "project": "Acme"}).text
        assert "بیمه" in picker
        expanded = client.get("/tools/research/questions",
                              params={"dataset": dataset, "project": "Acme", "seed": "بیمه",
                                      "limit": 200}).text
        assert "cycle" in expanded
        assert expanded.count("پرسش مشترک") >= 2      # the shared child appears under both parents
        assert "فرزند 55" in expanded                  # every sibling is reachable
        narrow = client.get("/tools/research/questions",
                            params={"dataset": dataset, "project": "Acme", "seed": "بیمه",
                                    "limit": 1}).text
        assert "Show" in narrow


def test_ui_page_detail_handles_encoded_urls_shared_canonicals_and_no_analytics(tmp_path):
    ws = Workspace(tmp_path / "config", tmp_path / "data", tmp_path / "exports")
    history = History(ws)
    history.add_project("Alpha")
    history.add_project("Beta")
    encoded = "https://example.org/%D8%A2/test"

    def run(project, title):
        rid = uuid4().hex
        shared = {"first_status": 200, "final_status": 200, "chain": [], "effective_indexability": "indexable",
                  "indexability_reason": "", "h1": "", "meta": "", "canonicals_html": [encoded], "words": 5,
                  "depth": 0, "observed_at": "2026-11-22T00:00:00+00:00", "markup": {}}
        pages = [dict(shared, evidence_id="page-000001", url=encoded, final_url=encoded, title=title,
                      content_hash="h-" + title),
                 dict(shared, evidence_id="page-000002", url="https://example.org/other",
                      final_url="https://example.org/other", title="Other", content_hash="h2")]
        _saved_run(ws, {"run_id": rid, "tool_id": "seo.audit", "status": "succeeded", "project": project,
                        "saved_target": None, "started_at": "2026-11-22T00:00:00Z",
                        "finished_at": "2026-11-22T00:00:30Z", "parameters": {"source": "https://example.org/"},
                        "counts": {"observed": 2}, "warnings": [],
                        "artifacts": ["findings.json", "snapshot.jsonl"]},
                   {"snapshot.jsonl": "\n".join(json.dumps(page) for page in pages) + "\n",
                    "findings.json": json.dumps({"schema_version": 1, "findings": []})})
        return rid

    alpha, beta = run("Alpha", "Alpha title"), run("Beta", "Beta title")
    with TestClient(create_app(ws, 8972), base_url="http://127.0.0.1:8972") as client:
        reply = client.get(f"/runs/{alpha}/page",
                           params={"url": encoded, "back": f"/runs/{alpha}?tab=pages&indexability=excluded"})
        assert reply.status_code == 200
        text = reply.text
        assert "Alpha title" in text and "Beta title" not in text
        assert "shares a canonical" in text            # the second page declares the same canonical
        assert "No traffic records cover this page" in text
        assert "indexability=excluded" in text          # the return link keeps the table filters
        # The same path in another project shows that project's own observation.
        assert "Beta title" in client.get(f"/runs/{beta}/page", params={"url": encoded}).text


def test_ui_project_context_survives_each_tool(tmp_path):
    origin = "http://127.0.0.1:8972"
    ws = Workspace(tmp_path / "config", tmp_path / "data", tmp_path / "exports")
    history = History(ws)
    history.add_project("Alpha")
    history.add_project("Beta")

    def dataset(project, query):
        rid = uuid4().hex
        _saved_run(ws, {"run_id": rid, "tool_id": "research.import", "status": "succeeded",
                        "project": project, "saved_target": None, "started_at": "2026-11-20T00:00:00Z",
                        "finished_at": "2026-11-20T00:00:05Z",
                        "parameters": {"kind": "serp", "provider": "Export", "observed": "2026-11-20",
                                       "locale": "en-US", "device": "desktop"},
                        "counts": {"rows": 1}, "warnings": [], "artifacts": ["dataset.json"]},
                   {"dataset.json": json.dumps({"schema_version": 1, "source": {
                       "kind": "serp", "provider": "Export", "observed": "2026-11-20",
                       "locale": "en-US", "device": "desktop", "skipped": 0, "capped": False},
                       "rows": [{"row": 1, "query": query, "url": "https://mine.test/a", "rank": 1}]})})
        return rid

    with TestClient(create_app(ws, 8972), base_url=origin) as client:
        headers = {"Origin": origin}
        home = BeautifulSoup(client.get("/", params={"project": "Beta"}).text, "html.parser")
        hrefs = {link["href"].split("?")[0] for link in home.select('nav.tasks a[href*="project=Beta"]')}
        assert {"/audit/new", "/tools/research", "/tools/search-traffic", "/tools/site-qa",
                "/review-queue", "/brief"} <= hrefs

        research = client.get("/tools/research", params={"project": "Beta"}).text
        assert 'name="project" value="Beta"' in research
        token = BeautifulSoup(research, "html.parser").select_one("input[name=token]")["value"]

        client.post("/brief/add", headers=headers,
                    data={"token": token, "project": "Beta", "query": "beta query"})
        assert [item["query"] for item in History(ws).brief_items("Beta")] == ["beta query"]
        assert History(ws).brief_items("Alpha") == []

        bad = client.post("/brief/add", headers=headers,
                          data={"token": token, "project": "Ghost", "query": "lost"})
        assert bad.status_code == 400
        assert History(ws).brief_items("Ghost") == []

        mine = dataset("Beta", "beta keyword")
        run = client.post("/tools/research", headers=headers,
                          data={"token": token, "project": "Beta", "host": "mine.test", "dataset": mine})
        assert run.status_code == 200
        created = run.url.path.rsplit("/", 1)[-1]
        assert json.loads((ws.runs_dir / created / "run.json").read_text(encoding="utf-8"))["project"] == "Beta"

        foreign = dataset("Alpha", "alpha keyword")
        rejected = client.post("/tools/research", headers=headers,
                               data={"token": token, "project": "Beta", "host": "mine.test", "dataset": foreign})
        assert rejected.status_code == 400


def test_ui_review_queue_orders_by_verified_severity_and_explains_why(tmp_path):
    origin = "http://127.0.0.1:8972"
    ws = Workspace(tmp_path / "config", tmp_path / "data", tmp_path / "exports")
    history = History(ws)
    history.add_project("Acme")
    rid = uuid4().hex
    pages = [{"evidence_id": "page-000001", "url": "https://example.org/a", "final_url": "https://example.org/a",
              "first_status": 500, "final_status": 500, "chain": [], "effective_indexability": "not_indexable_status",
              "indexability_reason": "HTTP status 500", "title": "", "words": 0, "depth": 0,
              "content_hash": "h1", "observed_at": "2026-11-20T00:00:00+00:00", "markup": {}},
             {"evidence_id": "page-000002", "url": "https://example.org/b", "final_url": "https://example.org/b",
              "first_status": 200, "final_status": 200, "chain": [], "effective_indexability": "indexable",
              "indexability_reason": "", "title": "B", "words": 5, "depth": 0, "content_hash": "h2",
              "observed_at": "2026-11-20T00:00:00+00:00", "markup": {}}]
    findings = [{"category": "error", "rule": "crawl.server_error", "detail": "https://example.org/a (500)",
                 "evidence_ids": ["page-000001"], "urls": ["https://example.org/a"]},
                {"category": "review", "rule": "seo.missing-meta", "detail": "https://example.org/b",
                 "evidence_ids": ["page-000002"], "urls": ["https://example.org/b"]}]
    _saved_run(ws, {"run_id": rid, "tool_id": "seo.audit", "status": "succeeded", "project": "Acme",
                    "saved_target": None, "started_at": "2026-11-20T00:00:00Z",
                    "finished_at": "2026-11-20T00:00:30Z", "parameters": {"source": "https://example.org/"},
                    "counts": {"observed": 2, "findings": 2}, "warnings": [],
                    "artifacts": ["findings.json", "snapshot.jsonl"]},
               {"snapshot.jsonl": "\n".join(json.dumps(page) for page in pages) + "\n",
                "findings.json": json.dumps({"schema_version": 1, "findings": findings})})
    data = History(ws).show(rid)
    audit = load_audit(Path(data["directory"]), data["manifest"])
    for rule, url in (("crawl.server_error", "https://example.org/a"), ("seo.missing-meta", "https://example.org/b")):
        page = next(item for item in audit.pages if item.url == url)
        History(ws).save_finding_review("Acme", rule, page.url, status="reviewed", note="decided",
                                        fingerprint=page.fingerprint, evidence_id=page.evidence_id, run_id=rid)
    _saved_run(ws, {"run_id": uuid4().hex, "tool_id": "research.import", "status": "succeeded",
                    "project": "Acme", "saved_target": None, "started_at": "2026-11-21T00:00:00Z",
                    "finished_at": "2026-11-21T00:00:05Z",
                    "parameters": {"kind": "gsc", "observed": "2026-11-20"}, "counts": {"rows": 1},
                    "warnings": [], "artifacts": ["dataset.json"]},
               {"dataset.json": json.dumps({"schema_version": 1,
                                            "source": {"kind": "gsc", "observed": "2026-11-20"},
                                            "rows": [{"row": 1, "url": "https://example.org/b", "clicks": 42}]})})
    with TestClient(create_app(ws, 8972), base_url=origin) as client:
        page = client.get("/review-queue", params={"project": "Acme"}).text
        dom = BeautifulSoup(page, "html.parser")
        rows = [row.get_text(" ", strip=True) for row in dom.select("table tr") if row.find("td")]
        assert "error-level" in rows[0] and "server_error" in rows[0].lower().replace(" ", "_")
        assert "42 clicks in Search Console data dated 2026-11-20" in rows[1]
        assert "traffic unknown" in rows[0]


def test_ui_review_queue_ignores_unrelated_runs_and_other_targets(tmp_path):
    origin = "http://127.0.0.1:8972"
    ws = Workspace(tmp_path / "config", tmp_path / "data", tmp_path / "exports")
    history = History(ws)
    history.add_project("Acme")
    history.add_target("Acme", "Blog", "website", "https://example.org/")
    history.add_target("Acme", "Docs", "website", "https://example.org/docs")
    blog = uuid4().hex
    _target_audit(ws, "Acme", "Blog", blog, "2026-11-20T00:00:00Z", "Same")
    with TestClient(create_app(ws, 8972), base_url=origin) as client:
        page = BeautifulSoup(client.get(f"/runs/{blog}", params={"tab": "findings",
                                                                 "rule": "seo.missing-title"}).text, "html.parser")
        token = page.select_one('input[name="token"]')["value"]
        client.post(f"/runs/{blog}/review-finding", headers={"Origin": origin},
                    data={"token": token, "rule": "seo.missing-title", "url": "https://example.org/a",
                          "status": "reviewed", "note": "Checked"})
    for index in range(25):
        _saved_run(ws, {"run_id": uuid4().hex, "tool_id": "research.import", "status": "succeeded",
                        "project": "Acme", "saved_target": None,
                        "started_at": f"2026-11-21T00:{index:02d}:00Z",
                        "finished_at": f"2026-11-21T00:{index:02d}:05Z", "parameters": {"kind": "serp"},
                        "counts": {"rows": 1}, "warnings": [], "artifacts": ["dataset.json"]},
                   {"dataset.json": json.dumps({"schema_version": 1, "source": {"kind": "serp"}, "rows": []})})
    _target_audit(ws, "Acme", "Docs", uuid4().hex, "2026-11-25T00:00:00Z", "Different")
    with TestClient(create_app(ws, 8972), base_url=origin) as client:
        queue = client.get("/review-queue", params={"project": "Acme"}).text
        assert "Checked" in queue and "current" in queue


def test_ui_review_queue_keeps_a_decision_and_reopens_it_when_the_page_changes(tmp_path):
    origin = "http://127.0.0.1:8972"
    ws = Workspace(tmp_path / "config", tmp_path / "data", tmp_path / "exports")
    History(ws).add_project("Acme")
    first = _audit_pages(ws, "Acme", uuid4().hex, started="2026-11-20T00:00:00Z", title="Same")
    with TestClient(create_app(ws, 8972), base_url=origin) as client:
        headers = {"Origin": origin}
        page = BeautifulSoup(client.get(f"/runs/{first}", params={"tab": "findings", "rule": "seo.missing-title"}).text,
                             "html.parser")
        form = page.select_one(f'form[action="/runs/{first}/review-finding"]')
        assert form is not None
        token = form.select_one('input[name="token"]')["value"]
        saved = client.post(form["action"], headers=headers,
                            data={"token": token, "rule": "seo.missing-title", "url": "https://example.org/a",
                                  "status": "reviewed", "note": "Rewrote the title"})
        assert saved.status_code == 200
        reviews = History(ws).finding_reviews("Acme")
        assert len(reviews) == 1
        assert reviews[0]["status"] == "reviewed" and reviews[0]["note"] == "Rewrote the title"
        queue = client.get("/review-queue", params={"project": "Acme"}).text
        assert "Missing title" in queue and "Rewrote the title" in queue and "current" in queue
        # A second save updates the same decision instead of adding another row.
        client.post(form["action"], headers=headers,
                    data={"token": token, "rule": "seo.missing-title", "url": "https://example.org/a",
                          "status": "ignored", "note": "Accepted"})
        reviews = History(ws).finding_reviews("Acme")
        assert len(reviews) == 1 and reviews[0]["status"] == "ignored" and reviews[0]["note"] == "Accepted"
        # A later audit changes the page: the decision reopens and the note survives.
        _audit_pages(ws, "Acme", uuid4().hex, started="2026-11-25T00:00:00Z", title="Different")
        queue = client.get("/review-queue", params={"project": "Acme"}).text
        assert "needs re-review" in queue and "Accepted" in queue
    # The decision lives in SQLite, so a fresh server still shows it.
    with TestClient(create_app(ws, 8972), base_url=origin) as client:
        again = client.get("/review-queue", params={"project": "Acme"}).text
        assert "Accepted" in again and "needs re-review" in again
    remove_saved_data(History(ws), "workspace")
    assert History(ws).finding_reviews("Acme") == []
