import csv
from io import StringIO
import json
from pathlib import Path

from bs4 import BeautifulSoup
from fastapi.testclient import TestClient
import pytest

from seo_analysis.research.providers import read_serpapi
from seo_analysis.storage.history import History
from seo_analysis.ui.studio import create_studio, studio_workspace


def sample():
    return json.loads(Path("docs/seo-workspace/example-serpapi.json").read_text("utf8"))


def adapt(rows):
    return read_serpapi(json.dumps(rows).encode(), "IR", "fa", "mobile", "example.test")


@pytest.mark.parametrize("changes", [dict(gl="us"), dict(hl="en"), dict(device="tablet"),
    dict(start=10), dict(engine="bing"), dict(location="Paris"), dict(tbm="nws")])
def test_reject_mixed_scope(changes):
    rows = sample()
    rows[-1]["search_parameters"].update(changes)
    with pytest.raises(ValueError):
        adapt(rows)


def test_incomplete_and_duplicate():
    rows = sample()
    rows[0]["organic_results"][1]["position"] = 3
    del rows[0]["related_questions"]
    rows[0]["related_searches"] = []
    bundle, days = adapt(rows)
    assert bundle.captures[0].status == "partial"
    assert [r["state"] for r in days[-1]["rows"]] == ["empty", "missing"]
    with pytest.raises(ValueError):
        adapt(rows + [rows[0]])


def test_provider_journey(tmp_path):
    ws = studio_workspace(tmp_path)
    history = History(ws)
    history.add_project("QA")
    history.add_project("Other")
    with TestClient(create_studio(ws), base_url="http://127.0.0.1:8766", headers={"Origin":"http://127.0.0.1:8766"}) as client:
        path = "/seo/data-providers"
        def doc(url):
            response = client.get(url)
            assert response.status_code == 200
            return BeautifulSoup(response.text, "html.parser").main

        page = doc(path + "?project=QA")
        fields = dict(project="QA", target="example.test", market="ir", language="fa",
                      device="mobile", token=page.select_one("[name=token]")["value"])
        rows = sample()
        rows[0]["search_parameters"]["api_key"] = "DONT_SAVE"
        rows[0]["search_metadata"]["json_endpoint"] = "DONT_SAVE"

        def send(data):
            return client.post(path, data=fields, files={"file": ("sample.json", json.dumps(data))})

        assert send(rows).status_code == 400
        fields["verified"] = "yes"
        assert send({"error": "DONT_SAVE"}).status_code == 400
        private = sample()
        private[2]["organic_results"][1]["link"] += "?api_key=DONT_SAVE"
        assert send(private).status_code == 400
        assert history.list_runs("QA") == []
        response = send(rows)
        assert response.status_code == 200, response.text[:300]
        receipt = doc(str(response.url))
        topic = doc("/seo/topic-research?project=QA&lookup=1&market=IR&seed="+rows[0]["search_parameters"]["q"])
        headline = topic.find("summary",string=lambda s:s and "Search headlines" in s)
        assert headline and response.url.params["dataset"] in headline.parent.find("a")["href"]
        urls = {a.text.strip():a["href"] for a in receipt.select("a")}
        assert "قیمت خودرو" in doc(urls["2026-01-02"]).text
        assert "خرید خودرو" in doc(urls["Inspect search results"]).text
        report = doc(urls["Position Changes"])
        assert "Improved +1" in report.text and "1 of 2" in report.text
        change, = report.select('table[data-layout="changes"] tbody tr')
        assert [cell.get_text(strip=True) for cell in change.select("td")[:3]] == [
            rows[0]["search_parameters"]["q"], "2", "1"
        ]
        assert "Unmeasured" in doc(urls["Position Changes"].replace("changes", "positions")).text
        for label, expected in [("Improved", 1), ("Lost", 0)]:
            link = next(a["href"] for a in report.select("a") if a.text.startswith(label))
            export = client.get(link + "&download=1").content.decode("utf-8-sig")
            records = list(csv.DictReader(StringIO(export)))
            assert len(records) == expected
            if expected:
                assert records[0]["Previous position"] == "2" and records[0]["Position"] == "1"
        assert client.get(str(response.url).replace("QA", "Other")).status_code == 404
        assert send(rows[::-1]).status_code == 200
        assert len(history.list_runs("QA")) == 3
        assert all("DONT_SAVE" not in p.read_text("utf8") for p in ws.runs_dir.rglob("*.json"))
        rows[0]["organic_results"][0]["title"] = "Changed"
        assert send(rows).status_code == 409


def test_all_movement_groups_and_dates(tmp_path):
    ws = studio_workspace(tmp_path)
    history = History(ws)
    history.add_project("QA", website="https://other.test/")
    rows = []
    for label, (old, new) in {"Lost": (1, 0), "New": (0, 2), "Improved": (2, 1),
                              "Declined": (1, 2), "Unchanged": (1, 1), "Neither": (0, 0)}.items():
        for row, rank in zip(sample()[:2], [old, new]):
            row["search_metadata"]["id"] += label
            row["search_parameters"]["q"] = label
            for result in row["organic_results"]:
                host = "example" if result["position"] == rank else "other"
                result["link"] = f"https://{host}.test/page"
            rows.append(row)
    origin = "http://127.0.0.1:8766"
    with TestClient(create_studio(ws), base_url=origin, headers={"Origin": origin}) as client:
        path = "/seo/data-providers?project=QA"
        token = BeautifulSoup(client.get(path).text, "html.parser").select_one("main [name=token]")["value"]
        data = dict(token=token, project="QA", target="example.test", market="IR",
                    language="fa", device="mobile", verified="yes")
        receipt = client.post(path, data=data, files={"file": ("sample.json", json.dumps(rows))})
        link = BeautifulSoup(receipt.text, "html.parser").select_one("main a.button")["href"]
        assert "target=example.test" in link
        export = client.get(link + "&download=1").content.decode("utf-8-sig")
        records = list(csv.DictReader(StringIO(export)))
        assert len(records) == 5
        assert all(r["Query"] == r["Change"] for r in records)
        assert "Choose a comparison date" in client.get(link + "&baseline=2026-01-02").text
        assert "Lost" in client.get(link.replace("organic-rankings", "domain-overview")).text


def test_public_provider_snapshots(tmp_path, monkeypatch):
    from seo_analysis.research import public_sources

    calls = []

    def fetch(url, params):
        calls.append(url)
        if "archive.org" in url:
            raise ValueError
        if "dns.google" in url:
            n = 1 if params["type"] == "A" else 28
            return dict(Status=0, Question=[dict(name="example.org.", type=n)],
                        Answer=[dict(type=n, data="sample")] * 2)
        return [dict(begin="2026-03-01T00:00:00Z", external_desc="Example update")]

    monkeypatch.setattr(public_sources, "_get", fetch)
    ws = studio_workspace(tmp_path)
    for name in ("QA", "Other"):
        History(ws).add_project(name)
    origin = "http://127.0.0.1:8766"
    with TestClient(create_studio(ws), base_url=origin, headers={"Origin": origin}) as client:
        path = "/seo/data-providers"
        doc = BeautifulSoup(client.get(path + "?project=QA&panel=research").text, "html.parser")
        assert not calls and doc.select_one(".dp-nav [aria-current]").text == "Public data"
        token = doc.select_one("main [name=token]")["value"]

        def send(domain):
            return client.post(path + "/public", files=[("token", (None, token)), ("project", (None, "QA")),
                               ("domain", (None, domain))] + [("source", (None, s)) for s in public_sources.NAMES])

        assert send("https://example.org/private").status_code == 400 and not calls
        response = send("example.org")
        assert response.status_code == 200 and "Example update" in response.text
        assert "Unavailable" in response.text and len(calls) == 4
        assert "<td>A</td><td>1</td>" in response.text
        assert client.get(str(response.url).replace("project=QA", "project=Other")).status_code == 404
        assert client.get(response.url).status_code == 200 and len(calls) == 4

        data = dict(token=token, project="QA", engine="Bing Webmaster Tools", domain="example.org",
                    start="2026-01-01", end="2026-01-31", scope="Global, all devices")
        raw = "Query,Clicks,Impressions\nقیمت,0,1000\nshop,500,1000\nrare,0,1\n"
        report = client.post(path + "/queries", data=data, files={"queries": ("q.csv", raw)})
        assert report.status_code == 200 and "1 to review" in report.text and "قیمت" in report.text
        assert "24.99% CTR" in report.text
        for row in ("shop,1,3", "invalid,5,1"):
            assert client.post(path + "/queries", data=data, files={"queries": ("q.csv", raw+row)}).status_code == 400


def test_public_ideas_keep_reference_terms_separate(monkeypatch):
    from seo_analysis.research import keyword_suggestions as sug

    def fetch(url, params):
        if "wikidata" in url:
            return {"search": [{"label": "olive farming"}]}
        if "stackexchange" in url:
            return {"items": [{"title": "olive &amp; farming"}]}
        return ["olive", ["olive oil", "olive oil"]]

    monkeypatch.setattr(sug, "_get", fetch)
    sug._fetch.cache_clear()
    try:
        result = sug.search("olive", "en", "US", ["Google autocomplete", "Wikidata", "Stack Exchange"])
        assert result["counts"] == {"Google autocomplete": 1, "Wikidata": 1, "Stack Exchange": 1}
        assert [r["term"] for r in result["items"] if r["checked"]] == ["olive oil"]
    finally:
        sug._fetch.cache_clear()
