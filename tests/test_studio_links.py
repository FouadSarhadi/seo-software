import csv
from io import StringIO
from pathlib import Path

from bs4 import BeautifulSoup
from fastapi.testclient import TestClient

from seo_analysis.research.links import compare, edges, normalize, site
from seo_analysis.storage.history import History
from seo_analysis.ui.links import REPORTS,TABS
from seo_analysis.ui.studio import create_studio, studio_workspace
from seo_analysis.web.extract import capture_markup

SAMPLE = (Path(__file__).parents[1]/"docs/seo-workspace/example-links.csv").read_bytes()
ORIGIN = "http://127.0.0.1:8766"


def test_attributes_and_direction():
    soup = BeautifulSoup('<main><a href="https://other.test/">A</a>'
                         '<a rel="nofollow" href="https://other.test/">B</a></main>',"html.parser")
    result = capture_markup(soup,"https://mine.test/")
    assert len(result["links"])==1
    rows, skipped = normalize([dict(r,source_url="https://mine.test/",row=i)
                               for i,r in enumerate(result["link_details"])])
    assert not skipped and len(edges(rows))==1 and not edges(rows,"best")
    assert [r["follow"] for r in rows]==["yes","no"]
    assert compare(rows,["mine.test"])[0]["mine.test"] == set()
    assert site("a.b.alpha.co.ir")=="alpha.co.ir"


def test_studio_links(tmp_path):
    ws=studio_workspace(tmp_path)
    history=History(ws)
    history.add_project("Site",website="https://example.test")
    history.add_project("Other")
    with TestClient(create_studio(ws),base_url=ORIGIN,headers={"Origin":ORIGIN}) as c:
        def doc(response):
            assert response.status_code==200,response.text[:500]
            return BeautifulSoup(response.text,"html.parser").main

        root="/seo/backlinks?project=Site"
        token=doc(c.get(root)).select_one("input[name=token]")["value"]
        common=dict(token=token,project="Site",target="example.test",rivals="rival.test")

        def upload(day, sample=SAMPLE):
            response=c.post("/seo/links/import",data=dict(common,observed=day,provider="Test",report="backlinks"),
                            files={"file":("test.csv",sample)})
            doc(response)
            return response.url.params["source"]

        rid=upload("2026-01-01")
        overview = doc(c.get("/seo/dashboard?project=Site"))
        card = overview.select_one(".dash-metrics a[href*='backlinks']")
        assert rid in card["href"]
        assert rid not in doc(c.get("/seo/dashboard?project=Other")).text
        params=dict(project="Site",source=rid,target="example.test",rivals="rival.test")
        for slug in REPORTS:
            doc(c.get("/seo/"+slug,params=params))
        for panel in TABS:
            doc(c.get("/seo/backlinks",params=dict(params,panel=panel)))
        def export(panel):
            response=c.get("/seo/backlinks",params=dict(params,panel=panel,download=1))
            return list(csv.DictReader(StringIO(response.content.decode("utf-8-sig"))))
        all_rows=export("All")
        assert len(all_rows)==4
        assert int(card.b.text)==len({r["Domain"] for r in all_rows})
        pairs = {(r["From"],r["To"]) for r in all_rows}
        assert f"{len(pairs)} backlink pairs" in card.text
        assert len({(r["From"],r["To"]) for r in all_rows})==3
        assert {r["Domain"] for r in all_rows}=={"alpha.co.ir","beta.test"}
        assert [r["Anchor"] for r in export("Best")]==["More"]
        assert [r["Anchor"] for r in export("Outbound")]==["Resource"]
        gap=doc(c.get("/seo/backlink-gap",params=params))
        assert {row.select_one("td").text:row.select("td")[3].text for row in gap.select("tbody tr")}=={
            "alpha.co.ir":"Shared","beta.test":"Unique","gamma.test":"Prospect"}
        assert c.get("/seo/backlinks",params=dict(params,project="Other")).status_code==404

        def decide(source, decision):
            return c.post("/seo/links/review",data=dict(common,source=source,domain="gamma.test",
                          kind="prospect",decision=decision,note="Reviewed"))
        doc(decide(rid,"Shortlisted"))
        newer=upload("2026-01-02")
        doc(decide(newer,"Shortlisted"))
        doc(decide(newer,"Contacted"))
        task,=history.tasks("Site")
        assert task["progress"]=="Contacted" and len(history.task_events(task["id"]))==2
        assert not history.tasks("Other")
        audit = dict(common,source=newer,domain="beta.test",kind="audit",decision="Investigate")
        doc(c.post("/seo/links/review",data=audit))
        assert c.post("/seo/links/review",data=dict(audit,domain="gamma.test")).status_code==404
        assert history.task("Site","links.audit.example.test","beta.test")["progress"]=="Investigate"
        both=doc(c.get(root+"&source="+newer+"&history=1"))
        assert "First observed 2026-01-01" in both.text and "Last observed 2026-01-02" in both.text
        short=upload("2026-01-03",(Path(__file__).parents[1]/"docs/seo-workspace/example-links-partial.csv").read_bytes())
        missing=doc(c.get("/seo/link-building",params=dict(params,source=short)))
        assert "Previously reviewed" in missing.text and "gamma.test" in missing.text
        assert "Contacted" in missing.select_one('select[name=decision] option[selected]').text
