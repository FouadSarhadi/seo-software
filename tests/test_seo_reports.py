import csv
from io import StringIO
from urllib.parse import parse_qs, urlsplit

from bs4 import BeautifulSoup
from fastapi.testclient import TestClient

from seo_analysis.core.artifacts import write_json
from seo_analysis.core.workspace import Workspace
from seo_analysis.research.observation_bundle import Capture, ObservationBundle, payload_digest
from seo_analysis.storage.history import History
from seo_analysis.ui.server import create_app

ORIGIN = "http://127.0.0.1:8972"


def dom(response):
    assert response.status_code == 200, response.text[:500]
    return BeautifulSoup(response.text, "html.parser")


def observation(key, market, device, status, results, *, effective=None):
    return Capture(
        id=key, query="اتوماسیون اداری", engine="Google", language="fa", device=device,
        requested_market=market, effective_market=effective, observed_at="2026-12-09T10:30:00+03:30",
        status=status, depth=30 if status == "complete" else 0,
        reason=None if status == "complete" else "Collector could not measure the requested scope.",
        results=results,
    )


def fixture_bundle(source_run_id="local-1"):
    rows = [dict(id=f"r{n}", kind="organic", rank=n, url="https://example.test/نرم-افزار",
                 title="=Fixture" if n == 1 else "متن فارسی", evidence=f"source line {n}")
            for n in range(1, 28)]
    rows.append(dict(id="f1", kind="feature", rank=1, url="https://other.test/", title="<script>plain</script>"))
    captures = [
        observation("desktop", "IR", "desktop", "complete", rows, effective="WORLDWIDE"),
        observation("empty", "US", "mobile", "complete", [], effective="US"),
        observation("failed", "IR", "mobile", "failed", []),
        observation("unsupported", "IR", "tablet", "unsupported", []),
    ]
    return ObservationBundle(schema_version=1, kind="serp", collector="Local fixture",
                             collector_version="1", source_run_id=source_run_id, target="example.test",
                             captures_sha256=payload_digest(captures), captures=captures)


def post_bundle(client, token, bundle, project="Persian", origin=ORIGIN):
    return client.post("/seo/import", data={"project": project, "token": token},
                       files={"file": ("observations.json", bundle, "application/json")},
                       headers={"Origin": origin}, follow_redirects=False)


def token_from(client):
    page = dom(client.get("/seo/keyword-overview?project=Persian"))
    return page.select_one("form[action='/seo/import'] input[name=token]")["value"]


def test_bundle_report_navigation_and_coverage(tmp_path):
    ws = Workspace(tmp_path / "config", tmp_path / "data", tmp_path / "exports")
    history = History(ws)
    history.add_project("Persian")
    history.add_project("English")
    with TestClient(create_app(ws, 8972), base_url=ORIGIN) as client:
        dashboard = dom(client.get("/seo?project=Persian"))
        links = dashboard.select(".seo-nav-group a")
        assert len(links) == 29
        for link in links:
            assert dom(client.get(link["href"])).h1
        token = token_from(client)
        fixture = fixture_bundle()
        payload = fixture.model_dump_json()
        assert post_bundle(client, token, payload, origin="http://elsewhere.test").status_code == 403
        assert post_bundle(client, "wrong", payload).status_code == 403
        saved = post_bundle(client, token, payload)
        assert saved.status_code == 303, saved.text
        url = saved.headers["location"]
        assert post_bundle(client, token, payload).headers["location"] == url
        assert len(history.list_runs(project="Persian")) == 1

        dataset = parse_qs(urlsplit(url).query)["dataset"][0]
        filtered = url + "&kind=organic&q=example&sort=rank&page=2"
        report = dom(client.get(filtered))
        assert "WORLDWIDE" in report.select_one(".seo-context").text
        assert "Page 2 of 2" in report.text
        assert [row["data-result"] for row in report.select("[data-result]")] == ["r26", "r27"]
        inspected = dom(client.get(report.select_one("[data-result] a")["href"]))
        assert "source line 26" in inspected.select_one("#result-evidence").text
        return_url = inspected.select_one("#result-evidence a")["href"]
        assert parse_qs(urlsplit(return_url).query)["page"] == ["2"]
        assert dom(client.get(return_url)).select_one("[data-result]")["data-result"] == "r26"
        export = client.get(report.find("a", string="Export filtered CSV")["href"])
        rows = list(csv.DictReader(StringIO(export.content.decode("utf-8-sig"))))
        assert len(rows) == 27 and rows[-1]["Result ID"] == "r27"
        assert rows[0]["Title"] == "'=Fixture"
        assert rows[0]["Requested market"] == "IR" and rows[0]["Effective market"] == "WORLDWIDE"
        assert "0 matching results" in dom(client.get(url + "&capture=empty")).text
        for capture in ("failed", "unsupported"):
            unavailable = dom(client.get(url + "&capture=" + capture))
            assert "Results unavailable" in unavailable.text
            assert "0 matching results" not in unavailable.text
        assert client.get(url + "&capture=missing").status_code == 404
        assert client.get(f"/seo/keyword-overview?project=English&dataset={dataset}").status_code == 404
        assert "No observations imported" in dom(client.get("/seo/keyword-overview?project=English")).text
        invalid = fixture.model_copy(update={"captures_sha256": "0" * 64})
        assert post_bundle(client, token, invalid.model_dump_json()).status_code == 400
        conflict = fixture.model_copy(update={"target": "other.test"})
        assert post_bundle(client, token, conflict.model_dump_json()).status_code == 400
        second = post_bundle(client, token, fixture_bundle("local-2").model_dump_json(), project="English")
        assert second.status_code == 303

    with TestClient(create_app(ws, 8972), base_url=ORIGIN) as client:
        assert len(dom(client.get(url)).select("[data-result]")) == 25
        assert "Local fixture" in dom(client.get(url + "&tab=coverage")).text


def test_existing_audit_entry_survives_new_shell(tmp_path):
    ws = Workspace(tmp_path / "config", tmp_path / "data", tmp_path / "exports")
    history = History(ws)
    history.add_project("Persian")
    run = ws.create_run_directory()
    write_json(run / "run.json", {
        "run_id": run.name, "tool_id": "seo.audit", "status": "failed", "project": "Persian", "saved_target": None,
        "started_at": "2026-12-08T10:30:00Z", "finished_at": "2026-12-08T10:31:00Z",
        "artifacts": [], "counts": {}, "warnings": ["Fixture stopped."], "parameters": {},
    })
    history.index(run)
    with TestClient(create_app(ws, 8972), base_url=ORIGIN) as client:
        report = dom(client.get("/seo/site-audit?project=Persian"))
        link = report.select_one(f"a[href^='/runs/{run.name}']")
        assert link and client.get(link["href"]).status_code == 200
        assert dom(client.get("/?project=Persian")).select_one("a[href='/seo?project=Persian']")
