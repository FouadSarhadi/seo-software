import csv
from io import StringIO
from urllib.parse import parse_qs, urlsplit

from bs4 import BeautifulSoup
from fastapi.testclient import TestClient

from seo_analysis.app.runner import ToolRunner
from seo_analysis.core import tools
from seo_analysis.core.workspace import Workspace
from seo_analysis.research.imports import ExportInput
from seo_analysis.research.keyword_views import matches
from seo_analysis.research.observation_bundle import Capture, ObservationBundle, payload_digest
from seo_analysis.storage.history import History
from seo_analysis.ui.server import create_app
from seo_analysis.ui.studio import create_studio

ORIGIN = "http://127.0.0.1:8972"
TERM = "نرم‌افزار اداری"


def dom(response):
    assert response.status_code == 200, response.text[:600]
    return BeautifulSoup(response.text, "html.parser")


def make_bundle():
    def capture(id, day, *, device="desktop", effective="IR", status="complete", entries=(), term=TERM):
        return Capture(id=id, query=term, engine="Google", language="fa", device=device,
                       requested_market="IR", effective_market=effective, observed_at=f"2026-12-{day:02d}T10:00:00Z",
                       status=status, depth=10 if status == "complete" else 0,
                       reason=None if status == "complete" else "Local source failure",
                       results=[dict(id=f"r{rank}", kind="organic", rank=rank, url=url) for rank, url in entries])
    captures = [
        capture("first", 1, entries=[(7, "https://example.ir/a"), (10, "https://example.ir/a")]),
        capture("second", 2, entries=[(4, "https://example.ir/a")]),
        capture("mobile", 3, device="mobile", entries=[(1, "https://example.ir/a")]),
        capture("wrong-term", 3, term="نرم افزار اداری", entries=[(1, "https://example.ir/a")]),
        capture("failed", 4, effective=None, status="failed"),
        capture("empty", 5, entries=[(1, "https://www.example.ir/a")]),
        capture("fallback", 6, effective="WORLDWIDE", entries=[(1, "https://example.ir/a")]),
        capture("return", 7, entries=[(2, "https://example.ir/a")]),
    ]
    return ObservationBundle(schema_version=1, kind="serp", target="example.ir", collector="Fixture",
                             collector_version="1", source_run_id="serps", captures=captures,
                             captures_sha256=payload_digest(captures))


def test_persian_match_modes_normalize_comparison_without_combining_metrics():
    assert matches("خرید نرم افزار اداري", TERM, "exact")
    assert matches("اداری نرم افزار", TERM, "phrase")
    assert not matches("اداری نرم افزار", TERM, "exact")
    assert matches("نرم افزارهای اداری", TERM, "broad")
    assert matches("چگونه نرم افزار نصب کنیم؟", "نرم افزار", "questions")
    assert matches("نرم افزار مالی", TERM, "related")


def test_keyword_discovery_lists_and_daily_tracking(tmp_path):
    ws = Workspace(tmp_path / "config", tmp_path / "data", tmp_path / "exports")
    history = History(ws)
    for project in ("Persian", "Other"):
        history.add_project(project)
    source = tmp_path / "keyword.csv"
    source.write_text(f"Keyword,Volume\n{TERM},50\nنرم افزار اداري,30\nخرید نرم افزار اداری,20\nبی‌ارتباط,\n",
                      encoding="utf-8")
    catalog = ToolRunner(ws).run(tools.IMPORT, ExportInput(str(source), "keywords", "Local fixture",
                                 "2026-12-10", locale="fa-IR"), project="Persian", log=lambda _: None)
    assert catalog.status == "succeeded"
    with TestClient(create_app(ws, 8972), base_url=ORIGIN) as client:
        start = dom(client.get("/seo/saved-keywords?project=Persian"))
        token = start.select_one('form[action="/seo/keywords/create-list"] input[name=token]')["value"]

        def action(operation, **fields):
            return client.post("/seo/keywords/" + operation, data={"project": "Persian", "token": token} | fields,
                               headers={"Origin": ORIGIN}, follow_redirects=False)
        initial = dict(name="Starter",market="IR")
        assert action("create-list",**initial,initial="valid\n,tag").status_code==400
        created = action("create-list",**initial,initial=TERM+",guide\n"+TERM+",unused\nblue")
        assert created.status_code==303
        page = dom(client.get(created.headers["location"]))
        assert "2 added. 1 duplicate" in page.text and "guide" in page.text and "unused" not in page.text
        assert action("create-list",**initial).status_code==400
        assert [td.text for td in page.select("details table tbody tr:first-child td")]==["Starter","IR","2","1","0"]
        assert action("create-list", name="Other list", market="IR",initial=TERM+",other").status_code==303
        move = action("move",list="Starter",destination="Other list",term=[TERM,"blue"])
        result = dom(client.get(move.headers["location"]))
        assert "1 transferred. 1 skipped" in result.text
        assert [row["value"] for row in result.select("input[name=term]")]==[TERM]
        for name in ("Seeds", "Copy"):
            assert action("create-list", name=name, market="IR").status_code == 303
        magic = dom(client.get("/seo/keyword-magic-tool?project=Persian",
                               params={"project": "Persian", "seed": TERM, "mode": "exact"}))
        values = magic.select('input[type=checkbox][name=row]')
        assert len(values) == 3
        assert len(magic.select("tbody a")) == 3
        export_href = magic.find("a", string="Export filtered CSV")["href"]
        rows = list(csv.DictReader(StringIO(client.get(export_href).content.decode("utf-8-sig"))))
        assert [r["Reported volume"] for r in rows] == ["50.0", "30.0", "20.0"]
        topics = dom(client.get("/seo/keyword-magic-tool-2-0", params={"project": "Persian", "seed": TERM}))
        assert topics.find("h2", string="Topic groups")
        bulk = dom(client.get("/seo/keyword-overview", params={"project": "Persian", "tab": "bulk",
                                                              "terms": "خرید نرم افزار اداری\nغایب"}))
        assert len(bulk.select("tbody tr")) == 1
        assert "Absent from the filtered source" in bulk.text
        limited = dom(client.get("/seo/keyword-magic-tool",
                                 params={"project": "Persian", "seed": TERM, "min_volume": 40}))
        assert len(limited.select("tbody tr")) == 1
        assert client.get(f"/seo/keyword-magic-tool?project=Other&catalog={catalog.run_id}").status_code == 404
        first = values[0]["value"]
        assert action("save-catalog", list="Seeds", catalog=catalog.run_id, row=first).status_code == 303
        duplicated = action("save-catalog", list="Seeds", catalog=catalog.run_id, row=first)
        assert "0+added" in duplicated.headers["location"]
        assert action("copy", list="Seeds", destination="Copy", term=TERM).status_code == 303
        keywords = dom(client.get("/seo/saved-keywords?project=Persian&list=Copy"))
        assert TERM in keywords.text and catalog.run_id in keywords.select_one("tbody a")["href"]
        excel = client.get("/seo/saved-keywords?project=Persian&list=Copy&download=1&format=xlsx")
        assert excel.content.startswith(b"PK")
        imported = client.post("/seo/keyword-list/import", data={"project": "Persian", "token": token, "list": "Copy"},
                               files={"file": ("terms.csv", "Keyword,Tag\nanother,beta\n".encode(), "text/csv")},
                               headers={"Origin": ORIGIN}, follow_redirects=False)
        assert imported.status_code == 303
        assert "beta" in dom(client.get("/seo/saved-keywords?project=Persian&list=Copy&q=beta")).text
        assert action("move", list="Copy", destination="Seeds", term="another").status_code == 303
        assert "another" not in dom(client.get("/seo/saved-keywords?project=Persian&list=Copy")).select_one("main").text

        created = action("create-campaign", name="Iran", host="example.ir", engine="Google", market="IR",
                         language="fa", device="desktop", collector="Fixture", start="2026-12-01")
        assert created.status_code == 303, created.text
        assert action("track", list="Seeds", campaign="Iran", term=TERM, active="2026-12-01").status_code == 303
        assert action("track", list="Seeds", campaign="Iran", term=TERM, active="2026-12-02").status_code == 303
        saved = client.post("/seo/import", data={"project": "Persian", "token": token},
                            files={"file": ("bundle.json", make_bundle().model_dump_json(), "application/json")},
                            headers={"Origin": ORIGIN}, follow_redirects=False)
        assert saved.status_code == 303, saved.text
        url = "/seo/position-tracking?project=Persian&campaign=Iran&through=2026-12-07"
        tracking = dom(client.get(url))
        cells = tracking.select('table[aria-label="Daily organic rankings"] td[data-state]')
        assert [c["data-state"] for c in cells] == ["Ranked", "Ranked", "Missing", "Failed",
                                                   "Outside depth", "Different market", "Ranked"]
        assert [cells[0].a.text.strip(), cells[1].a.text.strip(), cells[6].a.text.strip()] == ["7", "4", "2"]
        assert "+3 places" in cells[1].text and "places" not in cells[6].text
        assert parse_qs(urlsplit(cells[0].a["href"]).query)["capture"] == ["first"]
        checks_link = tracking.find("a", string="Export campaign checks CSV")["href"]
        checks = list(csv.DictReader(StringIO(client.get(checks_link).content.decode("utf-8-sig"))))
        assert [row["State"] for row in checks] == [cell["data-state"] for cell in cells]
        evidence = dom(client.get(cells[0].a["href"]))
        assert [row["data-result"] for row in evidence.select("[data-result]")] == ["r7", "r10"]
        assert client.get(url.replace("project=Persian", "project=Other")).status_code == 404

    with TestClient(create_app(ws, 8972), base_url=ORIGIN) as client:
        assert len(dom(client.get(url)).select('td[data-state]')) == 7

    with TestClient(create_studio(ws, 8972), base_url=ORIGIN) as client:
        assert client.get(url+"&span=999").status_code==400
        longer=dom(client.get(url.replace("12-07","12-14")+"&span=14&competitor=rival.test"))
        assert len(longer.select('td[data-state]'))==14
        assert len(longer.select('[data-measure="Ranked terms"] .missing'))==10
        assert longer.select_one('[data-measure="Ranked terms"] a bdi').text=="2026-12-14"
        point=longer.select_one('[data-measure="Ranked terms"] a')["href"]
        assert "span=14" in point and "competitor=rival.test" in point
        download=longer.find("a",string="Export campaign checks CSV")["href"]
        assert len(list(csv.DictReader(StringIO(client.get(download).content.decode("utf-8-sig")))))==14
