import csv
import json
from io import StringIO
from urllib.parse import parse_qs, urlsplit

from bs4 import BeautifulSoup
from fastapi.testclient import TestClient

from seo_analysis.app.runner import ToolRunner
from seo_analysis.core import tools
from seo_analysis.core.workspace import Workspace
from seo_analysis.research.imports import ExportInput
from seo_analysis.storage.history import History
from seo_analysis.ui.server import create_app
from seo_analysis.web.crawl import CrawlConfig

ORIGIN = "http://127.0.0.1:8972"


def page(response):
    assert response.status_code == 200, response.text[:500]
    return BeautifulSoup(response.text, "html.parser")


def test_audit_dashboard_to_export_and_comparison(site, tmp_path):
    ws = Workspace(tmp_path / "config", tmp_path / "data", tmp_path / "exports")
    history = History(ws)
    history.add_project("Audit")
    history.add_project("Other")
    target = site.base + "/map"
    site.add("/robots.txt", "User-agent: *")
    site.add("/map", "<urlset>" + "".join(f"<url><loc>{site.base}/{p}</loc></url>"
                                         for p in ("fix", "gone", "later")) + "</urlset>")
    site.add("/fix", "<html><main><h1>Fix</h1><p>Observed first page.</p></main></html>")
    site.add("/gone", "Gone", status=404)
    site.add("/later", "<html><main><h1>Later</h1><p>Another known page.</p></main></html>")

    def audit_run(limit):
        return ToolRunner(ws).run(tools.AUDIT, CrawlConfig(target, "", delay=0, allow_local=True, limit=limit),
                                  project="Audit", log=lambda _: None)

    first = audit_run(5)
    assert first.status == "succeeded"
    with TestClient(create_app(ws, 8972), base_url=ORIGIN) as client:
        dashboard = page(client.get("/seo?project=Audit"))
        issue = next(tr for tr in dashboard.select('table[aria-label="Audit issues"] tbody tr')
                     if tr.select_one('a[href*="seo.missing-title"]'))
        assert [cell.text.strip() for cell in issue.select("td")[1:]] == ["2", "2"]
        affected = page(client.get(issue.select("a")[1]["href"]))
        evidence = affected.select_one('a[href*="/evidence/"]')
        assert evidence and page(client.get(evidence["href"])).h1
        export = client.get(affected.find("a", string="Download CSV")["href"])
        rows = list(csv.reader(StringIO(export.content.decode("utf-8-sig"))))
        assert rows[1][0] == "URL"
        assert {row[0] for row in rows[2:]} == {site.base + "/fix", site.base + "/later"}
        finding = page(client.get(issue.select("a")[0]["href"]))
        review = finding.select_one(f'form[action="/runs/{first.run_id}/review-finding"]')
        assert review
        values = {node["name"]: node.get("value", "") for node in review.select('input[type="hidden"]')}
        assert client.post(review["action"], data=values | {"status": "reviewed"},
                           headers={"Origin": ORIGIN}).status_code == 200
        assert history.finding_reviews("Audit")
        assert client.get(f"/seo/site-audit?project=Other&audit={first.run_id}").status_code == 404

        site.add("/fix", "<html><title>Fixed title</title><main><h1>Fix</h1><p>Observed first page.</p></main></html>")
        second = audit_run(2)
        assert second.status == "partial"
        progress = page(client.get("/seo/site-audit?project=Audit&tab=progress&rule=seo.missing-title"))
        assert len(progress.select('table[aria-label="Audit progress"] tbody tr')) == 2
        comparison_link = progress.find("a", string="Compare the two latest measured runs")["href"]
        params = parse_qs(urlsplit(comparison_link).query)
        assert params["before"] == [first.run_id] and params["after"] == [second.run_id]
        compare_form = page(client.get(comparison_link))
        token = compare_form.select_one('form[action="/compare"] input[name="token"]')["value"]
        compared = client.post("/compare", data={"token": token, "before": first.run_id, "after": second.run_id},
                               headers={"Origin": ORIGIN}, follow_redirects=False)
        assert compared.status_code == 303
        result = client.get(compared.headers["location"] + "/files/comparison.json").json()
        states = {entry["state"] for entry in result["findings"] if entry["finding"]["rule"] == "seo.missing-title"}
        assert states == {"resolved", "unassessed"}
        themed = page(client.get("/seo/site-audit?project=Audit&tab=themes"))
        assert "Crawlability and HTTP" in themed.text
        assert themed.select_one(f'form[action="/runs/{second.run_id}/checks"] option[value="links"]')

        third = audit_run(5)
        assert third.status == "succeeded"
        progress = page(client.get("/seo/site-audit?project=Audit&tab=progress&rule=seo.missing-title"))
        assert len(progress.select('table[aria-label="Audit progress"] tbody tr')) == 3


def test_owned_traffic_source_rows_and_project_scope(tmp_path):
    ws = Workspace(tmp_path / "config", tmp_path / "data", tmp_path / "exports")
    history = History(ws)
    history.add_project("Owned")
    history.add_project("Other")
    files = {
        "gsc": "URL,Query,Clicks,Impressions\nhttps://example.test/,اتوماسیون,2,12\n"
               "https://example.test/,نرم افزار,3,18\nhttps://example.test/other,another,4,20\n",
        "ga4": "URL,Sessions,Conversions\nhttps://example.test/,14,1\n",
    }
    ids = {}
    for kind, content in files.items():
        path = tmp_path / (kind + ".csv")
        path.write_text(content, encoding="utf-8")
        run = ToolRunner(ws).run(tools.IMPORT, ExportInput(str(path), kind, "Fixture", "2026-12-10"),
                                 project="Owned", log=lambda _: None)
        assert run.status == "succeeded", json.dumps(run.warnings)
        ids[kind] = run.run_id

    with TestClient(create_app(ws, 8972), base_url=ORIGIN) as client:
        summary = page(client.get("/seo/organic-traffic-insights?project=Owned"))
        assert "GA4 sessions" in summary.text and "14" in summary.text
        landing = next(a for a in summary.select('a[href*="landing_page="]') if a.text == "https://example.test/")
        detail = page(client.get(landing["href"]))
        queries = detail.select("#landing-queries tbody tr")
        assert len(queries) == 2
        assert all("14" not in row.text for row in queries)
        assert queries[0].a["href"].startswith(f"/runs/{ids['gsc']}/dataset/")
        assert client.get(queries[0].a["href"]).status_code == 200
        assert client.get("/seo/organic-traffic-insights?project=Other&source=" + ids["gsc"]).status_code == 404
