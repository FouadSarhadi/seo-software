"""Cross-report search, explicit project selection and the audit portfolio."""
from bs4 import BeautifulSoup
from fastapi.testclient import TestClient

from seo_analysis.app.runner import ToolRunner
from seo_analysis.core import tools
from seo_analysis.research.imports import ExportInput
from seo_analysis.storage.history import History
from seo_analysis.ui.seo_reports import save_bundle
from seo_analysis.ui.studio import create_studio, studio_workspace
from test_competitive import corpus
from test_seo_reports import ORIGIN


def page(response):
    assert response.status_code == 200, response.text[:200]
    return BeautifulSoup(response.text, "html.parser")


def test_search_before_project_preserves_the_request_and_requires_a_choice(tmp_path):
    ws = studio_workspace(tmp_path / "studio")
    with TestClient(create_studio(ws, 8972), base_url=ORIGIN) as client:
        start = page(client.get("/studio/analyze", params={"query": "example.org/path"}))
        fields = {inp["name"]: inp["value"] for inp in start.select("#create-project input[type=hidden]")}
        assert fields["pending"] == "https://example.org/path" and fields["kind"] == "url"
        headers = {"Origin": ORIGIN}
        retry = client.post("/seo/projects", data=fields | {"name":""}, headers=headers)
        assert retry.status_code == 400
        assert 'name="pending"' in retry.text
        result = client.post("/seo/projects", data=fields | {"name":"My site"}, headers=headers)
        assert result.url.path == "/seo/domain-overview"
        assert result.url.params["target"] == "https://example.org/path"
        assert page(result).select_one("#quick-search")["value"] == result.url.params["target"]
        assert client.get("/studio/analyze?query=Example.ORG").url.params["target"] == "example.org"
        assert client.get("/studio/analyze?query=a.org&kind=keyword").url.params["seed"] == "a.org"
        assert client.get("/studio/analyze?query=a.org&project=unknown").status_code == 404
        for query in ("", "user:pass@example.org", "https://a.org:bad", "one\ntwo", "a" * 513):
            error = client.get("/studio/analyze", params={"query":query})
            assert page(error).select_one('[role="alert"]')
            assert "pass" not in str(error.url)
        History(ws).add_project("Two")
        choice = page(client.get("/studio/analyze", params={"query": "فارسی"}))
        assert not choice.select_one("#project [selected]")
        assert choice.select_one(".pending-search input[name=query]")["value"] == "فارسی"
        assert len(choice.select(".pending-search select option")) == 3


def test_search_uses_newest_matching_observation_in_this_project(tmp_path):
    ws = studio_workspace(tmp_path / "studio")
    history = History(ws)
    for project in ("A", "B", "C"):
        history.add_project(project, search_defaults=("IR","fa"))
    for project, date, locale, value in [
        ("A","2026-12-10","fa-IR",100), ("A","2026-12-04","fa-IR",200),
        ("A","2026-12-19","en-US",300), ("B","2026-12-20","fa-IR",400),
        ("C","2026-12-19","en-US",500),
    ]:
        source = tmp_path / f"source-{value}.csv"
        source.write_text(f"Keyword,Volume\nخودرو,{value}\n",encoding="utf-8")
        saved = ToolRunner(ws).run(tools.IMPORT,ExportInput(str(source),"keywords",f"Source {value}",
                                   date,locale=locale),project=project,log=lambda _:None)
        assert saved.status == "succeeded"
    with TestClient(create_studio(ws, 8972), base_url=ORIGIN) as client:
        for project, expected in [("A",100),("B",400),("C",None)]:
            response = client.get("/studio/analyze",params={"query":" خودرو ","project":project})
            doc = page(response)
            assert response.url.path == "/seo/keyword-magic-tool"
            assert response.url.params["seed"] == "خودرو" and "device" not in response.url.params
            if expected:
                assert str(expected) in doc.select_one("[data-basket] tbody").text
            else:
                assert "No matching keyword source" in doc.text
                assert not doc.select("[data-basket]") and "Source 500" not in doc.text


def test_site_audit_directory_filters_before_pagination(tmp_path):
    ws = studio_workspace(tmp_path / "studio")
    history = History(ws)
    for i in range(12):
        history.add_project(f"Site {i:02}",website=f"https://domain{i}.test")
    with TestClient(create_studio(ws, 8972), base_url=ORIGIN) as client:
        first = page(client.get("/seo/site-audit?order=project&size=10&search=sItE"))
        assert len(first.select(".audit-portfolio tbody tr")) == 10
        second = page(client.get(first.find("a",string="Next")["href"]))
        assert [x.text for x in second.select(".audit-portfolio td:first-child a")] == ["Site 10","Site 11"]
        result = page(client.get("/seo/site-audit?search=DOMAIN11&page=4&order=health"))
        assert result.select_one(".audit-portfolio td a").text == "Site 11"
        assert result.select_one("#audit-page")["value"] == "1"
        assert "search=DOMAIN11" in result.select_one(".audit-portfolio th a")["href"]
        assert "No project matches" in page(client.get("/seo/site-audit?search=absent")).text


def test_quick_domain_search_respects_region_then_pins_evidence(tmp_path):
    ws = studio_workspace(tmp_path / "studio")
    history = History(ws)
    history.add_project("Site",website="https://a.test/",search_defaults=("IR","fa"))
    history.add_project("Another",search_defaults=("US","en"))
    rid = save_bundle(history,"Site",corpus())
    save_bundle(history,"Another",corpus())
    with TestClient(create_studio(ws,8972),base_url=ORIGIN) as client:
        doc = page(client.get("/studio/analyze",params={"query":"a.test","project":"Site"}))
        nav = doc.select_one('nav[aria-label="Domain Overview"]')
        assert [x.text for x in nav.select("a")] == ["Overview","Growth Report","Compare by Countries"]
        assert [x.text for x in doc.select(".domain-kpis .tiles strong")] == ["5","3","4","2"]
        growth = page(client.get(nav.select("a")[1]["href"]))
        assert [x.text for x in growth.select(".domain-block .tiles strong")] == ["0","1","+1","1"]
        comparison = page(client.get(nav.select("a")[2]["href"]))
        assert rid in comparison.find("a",string="Export market coverage CSV")["href"]
        assert "Only one country" in comparison.text
        other = page(client.get("/studio/analyze",params={"query":"b.test/guide","project":"Another"}))
        assert not other.select(".domain-kpis") and "No verified searches for US / en" in other.text
        audit = page(client.get(other.find("a",string="Set up a Site Audit")["href"]))
        assert audit.select_one('input[name=url]')["value"] == "https://b.test/guide"
        assert client.get("/seo/site-audit?project=Site&setup=1&start_url=file:///private").status_code == 400
