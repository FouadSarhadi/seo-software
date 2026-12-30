from datetime import date
import json
import pytest
from fastapi.testclient import TestClient
from bs4 import BeautifulSoup

from seo_analysis.research import business, publishers
from seo_analysis.storage.history import History
from seo_analysis.ui.studio import create_studio, studio_workspace
from seo_analysis.ui import owned_sync


def test_feedback_and_context():
    report = dict(seed="office", rows=[dict(term=t, score=2) for t in
                  ("office price", "office cost", "office login")])
    business.rerank(report, {"office price": "commercial"})
    assert [r["term"] for r in report["rows"]] == ["office price", "office cost", "office login"]
    assert report["rows"][1]["adjustment"] > 0
    business.rerank(report, {})
    assert all(row["score"] == 2 for row in report["rows"])
    queries = ["office software", "office pricing", "cloud software", "bread"]
    site = dict(rows=[dict(query=q, site_impressions=20, site_clicks=1) for q in queries])
    pages = {t: [dict(url="https://example.org")] for t in queries}
    report = dict(seed="office software", rows=[])
    business.expand(report, site, pages, {}, {})
    assert not report["rows"]
    site["rows"].append(dict(query="office software demo", site_impressions=1, site_clicks=0))
    pages["office software demo"] = pages["office pricing"]
    business.expand(report, site, pages, {}, {})
    assert [row["term"] for row in report["rows"]] == ["cloud software"]


def test_publisher_and_project_preferences(tmp_path, monkeypatch):
    ws = studio_workspace(tmp_path)
    for name in ("First", "Second"):
        History(ws).add_project(name)
    def retrieve(name, *args):
        if name == "Google News":
            raise ValueError
        return [["Press", "Test article", "2025"]]*2
    monkeypatch.setattr(publishers, "retrieve", retrieve)
    origin = "http://127.0.0.1:8766"
    base = "/seo/data-providers"
    with TestClient(create_studio(ws), base_url=origin, headers={"Origin": origin}) as client:
        page = client.get(base+"?project=First&panel=publishers")
        token = BeautifulSoup(page.text, "html.parser").select_one("main [name=token]")["value"]
        def send(path, **values):
            data = dict(token=token, project="First", **values)
            return client.post(base+path, files=[(k,(None,v)) for k,v in data.items()])
        assert "Test article" in send("/publishers", topic="bread", community="cooking", source="Crossref").text
        result = send("/publishers", topic="bread", community="cooking", source="Open Library")
        assert "Test article" in result.text and "Test article" in client.get(str(result.url)+"&export=csv").text
        assert client.get(str(result.url).replace("project=First", "project=Second")).status_code == 404
        assert "local phrase" in send("/preferences", phrase="local phrase", preference="relevant").text
        assert "local phrase" not in client.get(base+"?project=Second&panel=collect").text
        assert "local phrase" not in send("/preferences", phrase="local phrase", preference="").text


def test_two_year_history(tmp_path, monkeypatch):
    from types import SimpleNamespace
    from seo_analysis.ui.owned_refresh import settings_for
    from datetime import datetime, timezone

    now = datetime(2026, 2, 1, tzinfo=timezone.utc)
    fields = dict(start="2024-01-01", end="2025-12-31", binding="sc-domain:example.org")
    settings_for("gsc", fields, now)
    with pytest.raises(ValueError):
        settings_for("ga4", fields, now)
    with pytest.raises(ValueError):
        settings_for("gsc", dict(fields, start="2023-12-31"), now)
    assert owned_sync.months_before(date(2024, 2, 29), 24) == date(2022, 2, 28)
    ws = studio_workspace(tmp_path)
    history = History(ws)
    history.add_project("First")
    history.set_google_connection("First", "gsc", fields["binding"], "Test")
    monkeypatch.setattr(owned_sync, "reporting_end", lambda: date(2026, 1, 1))
    calls = []
    def run(self, spec, request, **kwargs):
        calls.append(json.loads(kwargs["workflow"][7:])[2])
        return SimpleNamespace(status="succeeded", run_id=str(len(calls)))
    def read(*args, day, **kwargs):
        return {"source": {"sha256": "test"}, "rows": [dict(clicks=1, impressions=5, position=2)]}
    monkeypatch.setattr(owned_sync.ToolRunner, "run", run)
    monkeypatch.setattr(owned_sync, "read_daily", read)
    monkeypatch.setattr(owned_sync, "publish", lambda *args: args[5])
    monkeypatch.setattr(history, "google_connection", lambda *args: {"property_id": fields["binding"]})
    progress = {}
    result = owned_sync.collect(history,"First","gsc",fields,progress)
    assert result["source"]["partial"]
    assert result["daily"][0]["date"] == "2024-09-01"
    assert progress["completed"] == progress["total"] == 731*4
    assert len(calls) == 4*len(result["daily"])
