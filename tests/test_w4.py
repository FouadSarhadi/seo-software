import csv
from io import StringIO
from pathlib import Path

from bs4 import BeautifulSoup
from fastapi.testclient import TestClient

from seo_analysis.app.runner import ToolRunner
from seo_analysis.core import tools
from seo_analysis.research.competitive import analyze, index
from seo_analysis.research.competitive_panels import matched_pages, trend
from seo_analysis.research.imports import ExportInput
from seo_analysis.research.observation_bundle import ObservationBundle, payload_digest
from seo_analysis.storage.history import History
from seo_analysis.storage.keyword_store import KeywordStore
from seo_analysis.ui.seo_reports import save_bundle
from seo_analysis.ui.studio import create_studio, studio_workspace

DOCS = Path("docs/seo-workspace")
SAMPLE = ObservationBundle.model_validate_json((DOCS/"example-competition.json").read_bytes())
ORIGIN = "http://127.0.0.1:8766"


def test_rival_changes_all_standings():
    from itertools import product
    from types import SimpleNamespace
    from seo_analysis.research.competitive_panels import rival_changes
    ranks=list(product([None,1,2,3],repeat=4))
    rows=[dict(query=str(i),capture=SimpleNamespace(id="new"),ranks=[c,d],
               previous=dict(capture=SimpleNamespace(id="old"),ranks=[a,b]))
          for i,(a,b,c,d) in enumerate(ranks)]
    rows.append(dict(query="missing",previous=None))
    result,=rival_changes(rows,["a","b"],["domain","host"])
    assert sum(result["counts"].values())==256
    for (a,b,c,d), row in zip(ranks,result["rows"],strict=True):
        if None in (a,b,c,d):
            expected="Same standing" if (bool(a),bool(b))==(bool(c),bool(d)) else "Entered or left depth"
        elif (a-b)*(c-d)<0:
            expected="Overtook" if c<d else "Fell behind"
        else:
            expected="Tie change" if (a==b)!=(c==d) else "Same standing"
        assert row["change"]==expected


def test_paired_weighting():
    from types import SimpleNamespace
    from seo_analysis.research.competitive_panels import paired_reach
    def pair(q,old,new,volume):
        return dict(query=q,capture=SimpleNamespace(id="new"),ranks=[new],metric=dict(volume=volume),
                    metric_status="Matched",previous=dict(ranks=[old],capture=SimpleNamespace(id="old")))
    sample=[pair("red",1,11,30),pair("blue",12,4,70),pair("green",1,1,0),
            pair("amb",1,1,500),pair("AMB",1,None,500),pair("missing",None,2,None),
            dict(query="today only",previous=None)]
    result=paired_reach(sample,["a.test"],20)
    row,=result["rows"]
    assert result["count"]==6 and result["limit"]==10
    assert (row["before"],row["after"])==(4,4)
    assert (row["weighted_before"],row["weighted_after"],row["total"],row["measured"])==(30,70,100,3)
    assert sum(r[-2]=="Repeated normalized query" for r in result["evidence"])==2
    assert paired_reach([sample[2]],["a.test"],5)["rows"][0]["total"]==0
    assert paired_reach([],["a.test"],5)["count"]==0


def test_history_calendar_boundary():
    from seo_analysis.research.competitive_panels import history_days
    days=dict.fromkeys(["2024-02-28","2024-02-29","2024-03-31","2024-04-01"])
    assert list(history_days(days,"2024-03-31","1M"))==["2024-02-29","2024-03-31"]
    assert list(history_days(days,"2024-03-31","All time"))==list(days)[:3]


def test_page_swap_and_depth():
    days = index(SAMPLE)[0]["google","IR","fa","mobile",10]
    current = {r["query"]:r for r in analyze(days,max(days),["a.test","b.test"],"domain")["samples"]}
    old = current["red car"]["hits"][0][0].model_copy(update={"url":"https://a.test/prior"})
    previous = {"red car":dict(query="red car",hits=[[old]]),"not repeated":current["red bike"]}
    pages = matched_pages(current,previous)
    assert [(p["change"],p["delta"]) for p in pages]==[("New",1),("Unmeasured",None),("Lost",-1)]
    assert pages[0]["gained"]==pages[-1]["lost"]==["red car"]
    for _,n,before,after in trend(days,current,["a.test","b.test"],"domain",[(1,3),(4,10)]):
        assert all(sum(row["buckets"])==row["keywords"]<=n for row in before+after)


def test_held_out_recall():
    # Independent page and query labels for the rival, never used for target selection.
    days = index(SAMPLE)[0]["google","IR","fa","mobile",10]
    report = analyze(days,max(days),["b.test"],"host")
    assert dict(report["pages"])=={"https://b.test/item":{"red car":1,"blue car":1,"blue bike":2}}
    assert report["counts"]["b.test"]=={"red car","blue car","blue bike"}
    other = analyze(days,max(days),["nota.test"],"host")
    assert dict(other["pages"])=={"https://nota.test/item":{"green":1}}
    assert other["counts"]["nota.test"]=={"green"}
    scoped = analyze(days,max(days),["b.test","a.test"],"domain",peer_host=True)
    assert scoped["counts"]["a.test"]=={"red car","blue bike"}


def test_competitive_evidence(tmp_path):
    ws=studio_workspace(tmp_path)
    history=History(ws)
    history.add_project("QA")
    other = SAMPLE.captures[0].model_copy(update={"id":"second-country",
        "effective_market":"GB","requested_market":"GB","query":"different market"})
    captures = [*SAMPLE.captures,other]
    rid=save_bundle(history,"QA",SAMPLE.model_copy(update={"captures":captures,
        "captures_sha256":payload_digest(captures)}))
    store=KeywordStore(history)
    store.create_list("QA","Ideas","IR")
    store.create_list("QA","Unrelated","GB")
    result=ToolRunner(ws).run(tools.IMPORT,ExportInput(str(DOCS/"example-links.csv"),
        "backlinks","Example","2026-01-03"),project="QA",log=lambda _:None)
    assert result.status=="succeeded"
    links=next(r["id"] for r in history.list_runs("QA") if r["tool"]==tools.IMPORT.id)
    with TestClient(create_studio(ws),base_url=ORIGIN,headers={"Origin":ORIGIN}) as client:
        state=dict(project="QA",dataset=rid,target="a.test",rivals="b.test")
        def get(report,**extra):
            response=client.get("/seo/"+report,params=state|extra)
            assert response.status_code==200,response.text[:200]
            return response
        def export(report,**extra):
            return list(csv.DictReader(StringIO(get(report,download=1,**extra).content.decode("utf-8-sig"))))
        mixed=dict(target="a.test",rival1="a.test",match1="host",rival2="https://b.test/item",match2="url")
        gap=get("keyword-gap",**mixed).text
        panel=BeautifulSoup(gap,"html.parser").select_one(".rival-changes")
        assert "1 matched search" in panel.text
        assert "Entered or left depth (1)" in panel.text
        for anchor in panel.select("td a"):
            assert client.get(anchor["href"]).status_code==200
        download=client.get(panel.find("a",string="Export all rival changes")["href"])
        pairs=list(csv.DictReader(StringIO(download.content.decode("utf-8-sig"))))
        assert [p["Rival mode"] for p in pairs]==["host","url"]
        assert pairs[1]["Earlier standing"]=="Rival only" and pairs[1]["Current standing"]=="Behind"
        assert pairs[1]["Current target"]=="2" and pairs[1]["Current rival"]=="1"
        assert BeautifulSoup(get("compare-domains").content,"html.parser").select_one(".rival-changes")
        assert not BeautifulSoup(get("compare-domains",channel="paid").content,"html.parser").select_one(".rival-changes")
        assert "Shared 2 of 3" in gap and "Shared 2 of 4" in gap
        assert "Exact host" in gap and "Exact URL" in gap
        assert {r["Query"] for r in export("keyword-gap",**mixed,segment="Unique")}=={"red bike"}
        assert {r["Peer mode"] for r in export("keyword-gap",**mixed)}=={"domain","host","url"}
        source=ToolRunner(ws).run(tools.IMPORT,ExportInput(str(DOCS/"example-gap.csv"),
            "keywords","Gap sample","2026-01-02",locale="fa-IR"),project="QA",log=lambda _:None)
        metrics=dict(metrics=source.run_id)
        paired = BeautifulSoup(get("organic-rankings",**metrics).content,"html.parser").select_one(".paired-reach")
        assert "4 current searches lack" in paired.text
        target = paired.select_one("tbody tr")
        assert "0 / 1" in target.text and "100.0%" in target.text
        download=client.get(paired.a["href"])
        assert download.status_code==200
        evidence=list(csv.DictReader(StringIO(download.content.decode("utf-8-sig"))))
        assert {r["Query"] for r in evidence}=={"red car"}
        assert evidence[0]["Earlier reached"]=="0" and evidence[0]["Current reached"]=="1"
        assert float(evidence[0]["Volume"])==50 and evidence[0]["Catalog"]==source.run_id
        assert "Top 10 coverage" in get("domain-overview").text
        branded=dict(aliases="RED\nred car",branding="matched")
        brand_rows=export("organic-rankings",**branded)
        assert len(brand_rows)==3 and {r["Matched alias"] for r in brand_rows}=={"RED"}
        assert not export("organic-rankings",aliases="re",branding="matched")
        assert "2 of 3 distinct ranking searches" in get("organic-rankings",aliases="red").text
        assert {r["Query"] for r in export("organic-rankings",aliases="red",branding="unmatched")}=={"blue bike"}
        assert {r["Query"] for r in export("organic-rankings",**metrics,**branded,min_demand="1")}=={"red car"}
        assert export("organic-rankings",**metrics,intent="informational")[0]["Intent"]=="Informational"
        assert client.get("/seo/organic-rankings",params=state|dict(branding="matched")).status_code==200
        assert "Add at least one brand phrase" in get("organic-rankings",branding="matched").text
        measured=get("keyword-gap",**metrics).text
        assert "Multiple rows" in measured and "Transactional" in measured and "Missing" in measured
        assert "Shared 1 of 1" in get("keyword-gap",**metrics,min_demand="1").text
        zero=export("keyword-gap",**metrics,intent="informational",min_demand="0")
        assert {r["Query"] for r in zero}=={"blue bike"} and float(zero[0]["Reported volume"])==0
        assert all(r["Catalog"]==source.run_id for r in zero)
        for invalid in [dict(metrics=links),dict(metrics=source.run_id,day="2026-01-01"),
                        dict(metrics=source.run_id,min_demand="-1")]:
            assert client.get("/seo/keyword-gap",params=state|invalid).status_code==400
        overview=BeautifulSoup(get("domain-overview").text,"html.parser")
        market=overview.select_one('meter[aria-label="Ranked in GB"]').parent
        assert market.bdi.text=="GB" and market.span.text.endswith(" / 1")
        assert "different market" in client.get(market["href"]).text
        assert "different market" not in overview.text
        filtered=BeautifulSoup(get("domain-overview",mode="host",q="red").text,"html.parser")
        assert filtered.select_one('meter[aria-label="Ranked in GB"]').parent.span.text=="— / 0"
        regional=export("domain-overview",regional_csv=1)
        gb=next(r for r in regional if r["Compared market"]=="GB")
        assert gb["Common queries"]=="0" and gb["Ranked there"]==""
        ir=next(r for r in regional if r["Compared market"]=="IR")
        assert ir["Common queries"]=="5" and ir["Ranked there"]=="3"
        monthly=BeautifulSoup(get("domain-overview",granularity="months").text,"html.parser")
        assert {a.text for a in monthly.select("table[data-layout=series] a")}=={"2026-01-02"}
        filters=dict(section="competitors",target="b.test",rivals="",grouping="domain",min_overlap=50,min_shared=2)
        peer,=export("organic-rankings",**filters)
        assert [peer[k] for k in ("Host","Queries","Shared","Union")]==["a.test","3","2","4"]
        assert not export("organic-rankings",**(filters|dict(min_overlap=51)))
        assert not export("organic-rankings",**filters,host_contains="other")
        chart=BeautifulSoup(get("organic-rankings",**filters).text,"html.parser")
        point, = chart.select("main svg circle title")
        assert "a.test" in point.text and "2 shared" in point.text
        shared=chart.select_one("table[data-layout=competitors] a")["href"]
        assert "Shared" in client.get(shared).text and "match1=domain" in shared
        branded_chart=BeautifulSoup(get("organic-rankings",section="competitors",**branded).text,"html.parser")
        assert "Shared" in client.get(branded_chart.select_one("table[data-layout=competitors] a")["href"]).text
        assert "1 keywords" in client.get(branded_chart.select_one("table[data-layout=competitors] a")["href"]).text
        for invalid in [dict(min_overlap=101),dict(min_shared=-1),dict(grouping="url")]:
            assert client.get("/seo/organic-rankings",params=state|filters|invalid).status_code==400
        pages=export("top-pages",cohort="New")
        assert len(pages)==1 and pages[0]["Current keywords"]=="2" and pages[0]["Delta"]=="1"
        assert not export("organic-rankings",section="positions",band="4")
        assert len(export("top-pages",page_url="shop.a.test"))==1
        timeline=export("top-pages",inspect="https://a.test/item",timeline=1,period="1M")
        assert [(r["Shared searches"],r["Ranking searches"],r["Best position"]) for r in timeline]==[
            ("1","0",""),("5","2","1")]
        assert len(export("top-pages",day="2026-01-01",inspect="https://a.test/item",timeline=1))==1
        assert not export("organic-rankings",section="changes",change_filter="switched")
        assert client.get("/seo/top-pages",params=state|dict(period="bad")).status_code==400
        assert export("organic-rankings",section="competitors")[0]["Union"]=="4"
        doc=BeautifulSoup(get("keyword-gap",segment="Weaker").text,"html.parser")
        form=doc.select_one("form[action*=save-gap]")
        assert "Unrelated" not in form.text
        token=form.select_one("[name=token]")["value"]
        payload=dict(token=token,project="QA",dataset=rid,list="Ideas",row=form.select_one("[name=row]")["value"])
        assert client.post("/seo/keywords/save-gap",data=payload|{"list":"Unrelated"}).status_code==400
        assert client.post("/seo/keywords/save-gap",data=payload|{"row":"invalid"}).status_code==400
        assert "red car" in client.post("/seo/keywords/save-gap",data=payload).text
        response=client.post("/seo/panels/answers",data=dict(project="QA",token=token),
                             files={"file":("answers.json",(DOCS/"example-answers.json").read_bytes())})
        ai=response.url.params["dataset"]
        text=get("domain-overview",target="atlas.test",rivals="example.test",answers=ai,
                 brand="Atlas Bikes",links=links).text
        assert "3 active links from 2 referring domains" in text
        peers=export("compare-domains",target="atlas.test",rivals="example.test",links=links,
                     channel="backlinks",channel_csv=1)
        assert [r["Active pairs"] for r in peers]==["","3"]
        assert peers[1]["Referring domains"]=="2"
        assert "2 answers · 1 mentioning Atlas Bikes · 1 citing" in text
        assert "1 answer · 1 mentioning Atlas Bikes · 0 citing" in text
        assert client.get("/seo/domain-overview",params=state|dict(links=ai)).status_code==404


def test_lost_url_returns_to_original_cohort(tmp_path):
    ws=studio_workspace(tmp_path)
    history=History(ws)
    history.add_project("QA")
    captures = [c.model_copy(deep=True) for c in SAMPLE.captures]
    old = next(c for c in captures if c.id=="old")
    old.results[0].url="https://a.test/old-page"
    old.results[0].rank=8
    rid=save_bundle(history,"QA",SAMPLE.model_copy(update={"captures":captures,
        "captures_sha256":payload_digest(captures)}))
    with TestClient(create_studio(ws),base_url=ORIGIN,headers={"Origin":ORIGIN}) as client:
        args=dict(project="QA",dataset=rid,target="a.test",period="1M",baseline="2026-01-01",day="2026-01-02")
        report=client.get("/seo/top-pages",params=args|dict(cohort="Lost",page_url="old-page",q="red"))
        prior=BeautifulSoup(report.text,"html.parser").select_one("table[data-layout=pages] a")
        detail=BeautifulSoup(client.get(prior["href"]).text,"html.parser")
        assert "URL evidence / 2026-01-01" in detail.text
        contests=detail.select_one(".page-contests")
        assert "Left depth" in contests.text
        assert "https://a.test/item" in contests.text and "https://b.test/item" in contests.text
        export=client.get(contests.find("a",string="Export competing pages")["href"])
        old_row,new_row=csv.DictReader(StringIO(export.content.decode("utf-8-sig")))
        assert old_row["Rank"]=="8" and new_row["Rank"]==""
        assert new_row["Other target rank"]=="2" and new_row["Outside rank"]=="1"
        for anchor in contests.select("td a"):
            assert client.get(anchor["href"]).status_code==200
        link=BeautifulSoup(report.text,"html.parser").find("a",string="Generate SEO brief")["href"]
        brief=BeautifulSoup(client.get(link).text,"html.parser")
        assert brief.select_one("textarea[name=terms]").text=="red car"
        assert brief.select_one("input[name=target]")["value"]==""
        assert client.get(link.replace("old-page","absent")).status_code==404
        current=client.get("/seo/top-pages",params=args|dict(inspect="https://a.test/item"))
        check=BeautifulSoup(current.text,"html.parser").select_one(".page-contests")
        assert "No capture" in check.text and "Unpaired" in check.text and "Entered depth" in check.text
        assert "/ad" not in check.text
        all_pages=BeautifulSoup(client.get("/seo/top-pages",params=args).text,"html.parser")
        item=all_pages.find("a",string="https://a.test/item").parent
        current_link=item.find("a",string="Generate SEO brief")["href"]
        template=BeautifulSoup(client.get(current_link).text,"html.parser")
        assert template.select_one("[name=terms]").text.splitlines()==["blue bike","red car"]
        assert template.select_one("input[name=target]")["value"]==""

        returned=client.get(detail.select_one("#back-report")["href"])
        for key,val in report.url.params.items():
            assert returned.url.params[key]==val
        for kind,count in [("three",1),("ten",0),("switched",1)]:
            csv_data=client.get("/seo/organic-rankings",params=args|dict(section="changes",change_filter=kind,download=1))
            rows=list(csv.DictReader(StringIO(csv_data.content.decode("utf-8-sig"))))
            assert len(rows)==count
            if count:
                assert rows[0]["Places gained"]=="6" and rows[0]["Ranking URL changed"]=="True"


def test_recorded_feature_positions(tmp_path):
    ws=studio_workspace(tmp_path)
    history=History(ws)
    history.add_project("QA")
    fixture=ObservationBundle.model_validate_json((DOCS/"example-features.json").read_bytes())
    dataset=save_bundle(history,"QA",fixture)
    state=dict(project="QA",target="example.test",dataset=dataset,focus_capture="fa2",section="features")
    with TestClient(create_studio(ws),base_url=ORIGIN) as client:
        def export(**params):
            result=client.get("/seo/organic-rankings",params=state|dict(download=1)|params)
            assert result.status_code==200
            return list(csv.DictReader(StringIO(result.content.decode("utf-8-sig"))))
        row,=export()
        assert (row["Feature slot"],row["Best organic"],row["Feature URL"])==("1","2","https://example.test/guide")
        assert export(target="https://example.test/guide",mode="url")[0]["Best organic"]==""
        assert not export(target="rival.test")
        assert not export(focus_capture="fa1")
        assert len(export(section="positions"))==1
        doc=BeautifulSoup(client.get("/seo/organic-rankings",params=state).content,"html.parser")
        table=doc.select_one("table[aria-label='Recorded target features']")
        assert "Synthetic feature record" in client.get(table.select_one("a[href*='evidence=']")["href"]).text
        assert "Not recorded" in client.get(table.find("a",string="Feature history")["href"]).text
