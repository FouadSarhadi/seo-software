import csv
from io import StringIO
from pathlib import Path

from bs4 import BeautifulSoup
from fastapi.testclient import TestClient

from seo_analysis.app.runner import ToolRunner
from seo_analysis.core import tools
from seo_analysis.research.imports import ExportInput
from seo_analysis.research.observation_bundle import ObservationBundle
from seo_analysis.storage.history import History
from seo_analysis.storage.keyword_store import KeywordStore
from seo_analysis.ui.seo_reports import save_bundle
from seo_analysis.ui.studio import create_studio, studio_workspace

DOC = Path("docs/seo-workspace")
ORIGIN = "http://127.0.0.1:8766"


def test_volume_comparison_requires_matching_scope_and_unique_rows():
    from seo_analysis.ui.keyword_routes import comparison_rows, group_overview
    a=dict(source=dict(locale="fa-IR",observed="2026-01-03"),rows=[dict(query="red",volume=0,row=1)])
    def status(data):
        return next(comparison_rows(a,data,["red"]))[1]
    assert status(a)=="Same reported volume"
    assert status(a|dict(source=a["source"]|dict(device="mobile")))=="Different or unknown device"
    assert status(a|dict(source={}))=="Different or unknown locale"
    assert status(a|dict(source=dict(locale="fa_IR")))=="Different or unknown date"
    assert status(a|dict(rows=a["rows"]*2))=="Multiple source rows"
    assert status(a|dict(rows=[dict(query="red",row=1)]))=="Unknown volume"
    groups = group_overview([dict(term=t,topic=t,volume=v) for t,v in
                             [("empty",None),("duplicate",4),("duplicate",3),("zero",0)]],"volume")
    assert [g["volume"] for g in groups]==[0,None,None]


def test_reconcile_compare_and_refresh(tmp_path):
    ws = studio_workspace(tmp_path)
    history = History(ws)
    history.add_project("Research")
    store = KeywordStore(history)
    store.create_list("Research","Ideas","IR")
    source = ToolRunner(ws).run(tools.IMPORT, ExportInput(str((DOC/"w3-catalog.csv").resolve()),
        "keywords","Example","2026-01-03",locale="fa-IR"),project="Research",log=lambda _:None)
    assert source.status == "succeeded"
    ids = [save_bundle(history,"Research",ObservationBundle.model_validate_json((DOC/f"w3-{name}.json").read_bytes()))
           for name in ("search","reference")]
    with TestClient(create_studio(ws),base_url=ORIGIN,headers={"Origin":ORIGIN}) as client:
        def doc(path, **params):
            result = client.get(path,params=params) if params else client.get(path)
            assert result.status_code == 200,result.text[:180]
            return BeautifulSoup(result.content,"html.parser").main

        def records(path):
            return list(csv.DictReader(StringIO(client.get(path).content.decode("utf-8-sig"))))

        fields = dict(project="Research",catalog=source.run_id,region="IR",language="fa")
        bulk = doc("/seo/keyword-magic-tool-2-0", **fields, tab="bulk", min_volume="20",
                   terms="خرید خودرو\nred car\nmissing")
        rows = records(bulk.select_one("a[href*='reconcile=1']")["href"])
        assert [r["Status"] for r in rows] == ["Matched","Matched","Filtered","Missing"]
        assert any(r["Intent"]=="Transactional" and float(r["Provider KD"])==35
                   and float(r["CPC (USD)"])==0.12 for r in rows[:2])
        assert {float(r["Reported volume"]) for r in rows[:2]} == {50,40}
        assert "2 phrases with one measured row" in doc("/seo/keyword-magic-tool",**fields).text
        filtered = doc("/seo/keyword-magic-tool",**fields,intent="Transactional",min_difficulty="30",
                       max_difficulty="35",min_cpc_usd="0",max_cpc_usd="0.12")
        assert [x.text for x in filtered.select("[data-basket] tbody td:nth-child(2) bdi")] == ["خرید خودرو"]
        assert filtered.select_one("[name=min_cpc_usd]")["value"] == "0"
        sorted_doc = doc(filtered.find("a",string="Provider KD")["href"])
        assert len(sorted_doc.select("[data-basket] tbody tr")) == 1
        assert sorted_doc.select_one('[aria-sort="descending"] a').text == "Provider KD"
        assert not doc("/seo/keyword-magic-tool",**fields,max_cpc_usd="0").select("[data-basket]")
        for invalid in [{"min_difficulty":"101"},{"min_cpc_usd":"nan"},{"max_difficulty":"-1"},
                        {"min_cpc_usd":"5","max_cpc_usd":"1"}]:
            assert client.get("/seo/keyword-magic-tool",params=fields|invalid).status_code==400
        group = doc("/seo/keyword-magic-tool",**fields).select_one("a[href*='subtopic=car']")
        assert len(doc(group["href"]).select("tbody tr")) == 1
        assert "does not verify" in doc("/seo/keyword-magic-tool", **(fields|{"region":"FR"})).text
        magic = doc("/seo/keyword-magic-tool",**fields,questions="yes",mode="broad",seed="خودرو")
        assert len(magic.select("tbody tr")) == 1
        token = magic.select_one("[name=token]")["value"]
        groups = doc("/seo/keyword-magic-tool-2-0",**fields,group_order="volume")
        summary = records(groups.select_one("a[href*='export_groups=1']")["href"])
        assert [float(g["Reported volume"]) for g in summary if g["Measured"]=="1"] == [15,10]
        assert len([g for g in summary if g["Measured"]=="0"])==2
        other = ToolRunner(ws).run(tools.IMPORT, ExportInput(str((DOC/"example-keywords.csv").resolve()),
            "keywords","Second","2026-01-03",locale="fa-IR"),project="Research",log=lambda _:None)
        payload=dict(project="Research",token=token,catalog=source.run_id,report="keyword-overview")
        phrases = ["red car","missing","red car"]+[f"term {n}" for n in range(997)]
        def save(lines):
            return client.post("/seo/keyword-batch",data=dict(payload,phrases="\n".join(lines)))
        assert save(phrases+["extra"]).status_code==400
        saved=save(phrases)
        assert saved.status_code==200 and "terms=" not in str(saved.url)
        batch=saved.url.params["batch"]
        assert save(phrases).url.params["batch"]==batch
        history.add_project("Other")
        isolated = ToolRunner(ws).run(tools.IMPORT, ExportInput(str((DOC/"example-keywords.csv").resolve()),
            "keywords","Other","2026-01-03",locale="fa-IR"),project="Other",log=lambda _:None)
        assert client.get("/seo/keyword-overview",params=dict(project="Other",catalog=isolated.run_id,
                          tab="bulk",batch=batch)).status_code==404
        assert client.get("/seo/keyword-overview",params=dict(fields,tab="bulk",compare=isolated.run_id)).status_code==400
        compared=doc("/seo/keyword-overview",**fields,tab="bulk",batch=batch,compare=other.run_id,min_volume="20")
        assert "Different reported volume" in compared.text and "1 repeated lines removed" in compared.text
        assert "term 996" not in compared.text
        last=doc("/seo/keyword-overview",**fields,tab="bulk",batch=batch,review_page="20")
        assert "term 996" in last.text
        evidence=records(compared.select_one("a[href*='export_compare=1']")["href"])
        assert len(evidence)==1998 and [float(r["Reported volume"]) for r in evidence[:2]]==[10,50]
        assert len(records(compared.select_one("a[href*='reconcile=1']")["href"]))==999
        assert client.get("/seo/keyword-overview",params=dict(fields,tab="bulk",batch="unknown")).status_code==404
        assert client.get("/seo/keyword-overview",params=dict(fields,tab="bulk",compare=source.run_id)).status_code==400

        earlier=ToolRunner(ws).run(tools.IMPORT,ExportInput(str((DOC/"example-history.csv").resolve()),
            "keywords","Example","2026-01-01",locale="fa-IR"),project="Research",log=lambda _:None)
        timeline=doc(compared.select_one("a[href*='volume_history=1']")["href"])
        assert "term 996" not in timeline.text
        section=timeline.select_one("#volume-history")
        assert "2 dates" in section.text
        series=records(section.select_one("a[href*='volume_csv=1']")["href"])
        assert len(series)==1998 and series[-1]["Requested"]=="term 996"
        assert [float(r["Reported volume"]) for r in series[:2]]==[0,10]
        assert series[0]["Change"]=="" and float(series[1]["Change"])==10
        assert {r["Catalog"] for r in series}=={earlier.run_id,source.run_id}
        assert all(r["State"]=="Missing term" and r["Change"]=="" for r in series[2:4])
        assert "Reported volume history" not in doc(section.select_one("td a")["href"]).text

        def post(op, **kwargs):
            result = client.post("/seo/keywords/"+op,data=dict(project="Research",token=token,**kwargs),
                                 follow_redirects=False)
            assert result.status_code==303,result.text
        post("save-catalog",list="Ideas",catalog=source.run_id,row=[r["Source row"] for r in rows[:2]])
        assert len(store.members("Research","Ideas")) == 1
        overview = doc("/seo/keyword-overview",project="Research",dataset=ids[0],capture="fa2")
        assert "fa-IR" in overview.select_one(".seo-kpis").text
        result = doc(overview.select_one("a[href*='compare_samples']")["href"])
        assert "2 shared URLs" in result.text and "0 identical positions" in result.text
        post("create-campaign", name="Monitor",host="example.test",engine="Google",language="fa",
             device="mobile",market="IR",collector="Fixture",start="2026-01-01")
        for _ in range(2):
            for capture in ("fa2","en2"):
                post("save-observation",list="Ideas",dataset=ids[0],capture=capture)
            post("track",list="Ideas",campaign="Monitor",term=["خرید خودرو","red car"])
        assert len(store.tracked("Research","Monitor")) == 2
        base="/seo/position-tracking?project=Research&campaign=Monitor&competitor=rival.test&through=2026-01-0"
        board=doc(base+"2")
        assert "rival.test" in board.select_one("#pages-ranked").text
        assert "-1 places" in board.select_one("#alerts").text
        pending=doc(base+"3")
        queue=records(pending.select_one("a[href*='queue_export']")["href"])
        assert {r["Reason"] for r in queue} == {"Stale","Partial"}
        assert all(r["Last complete"].startswith("2026-01-02") for r in queue)
        response=client.post("/seo/import",data=dict(project="Research",campaign="Monitor",through="2026-01-03",
            token=token,destination="position-tracking"),files={"file":("refresh.json",(DOC/"w3-refresh.json").read_bytes())})
        assert response.url.params["campaign"]=="Monitor"
        refreshed=doc(base+"3")
        assert "Later attempt" in refreshed.select_one("#queue").text
        assert len(refreshed.select('td[data-state="Ranked"]')) == 6
        assert "No pending" not in refreshed.select_one("#queue").text


def test_feature_history(tmp_path):
    ws=studio_workspace(tmp_path)
    history=History(ws)
    history.add_project("Research")
    history.add_project("Other")
    bundle=ObservationBundle.model_validate_json((DOC/"example-features.json").read_bytes())
    rid=save_bundle(history,"Research",bundle)
    save_bundle(history,"Research",bundle.model_copy(update={"collector_version":"2","source_run_id":"revision"}))
    save_bundle(history,"Other",bundle)
    with TestClient(create_studio(ws),base_url=ORIGIN,headers={"Origin":ORIGIN}) as client:
        def view(capture):
            response=client.get("/seo/keyword-overview",params=dict(project="Research",dataset=rid,
                                                                    capture=capture,feature_history=1))
            assert response.status_code==200
            return BeautifulSoup(response.content,"html.parser").select_one("#features")
        page=view("fa2")
        assert len(page.select("tbody tr"))==2 and "Not recorded" in page.text
        target=page.select_one("a[href*='evidence=feature1']")["href"]
        assert "Synthetic feature record" in client.get(target).text
        limited=client.get(page.select_one("a[href*='recorded=1']")["href"])
        assert len(BeautifulSoup(limited.content,"html.parser").select("#features tbody tr"))==1
        export=client.get(page.select_one("a[href*='feature_csv=1']")["href"])
        rows=list(csv.DictReader(StringIO(export.content.decode("utf-8-sig"))))
        assert [(r["Capture"],r["Slot"]) for r in rows]==[("fa2","1"),("fa1","")]
        assert all(r["Dataset"]==rid for r in rows)
        for key in ("wrong-market","incomplete"):
            assert "Choose a complete observation" in view(key).text


def test_keyword_ideas_match_discovery(tmp_path):
    ws=studio_workspace(tmp_path)
    history=History(ws)
    history.add_project("Research")
    bundle=ObservationBundle.model_validate_json((DOC/"w3-search.json").read_bytes())
    rid=save_bundle(history,"Research",bundle)
    path="/seo/keyword-overview"
    params=dict(project="Research",dataset=rid,capture="en2",ideas=1)
    with TestClient(create_studio(ws),base_url=ORIGIN,headers={"Origin":ORIGIN}) as client:
        before=BeautifulSoup(client.get(path,params=params).content,"html.parser")
        assert "No matching evidence" in before.select_one("#ideas").text
        fields=dict(project="Research",token=before.select_one("input[name=token]")["value"],
                    market="IR",language="fa",device="mobile",engine="Google",observed="2026-01-02")
        def upload(**extra):
            result=client.post("/seo/discovery/import",data=fields|extra,
                               files={"file":("ideas.csv",(DOC/"example-ideas.csv").read_bytes())})
            assert result.status_code==200
            return result.url.params["source"]
        source=upload()
        wrong=upload(device="desktop")
        assert client.get(path,params=dict(params,ideas_source=wrong)).status_code==404
        assert client.get(path,params=dict(params,capture="en1",ideas_source=source)).status_code==404
        section=BeautifulSoup(client.get(path,params=params).content,"html.parser").select_one("#ideas")
        assert len(section.select("tbody tr"))==2 and "price today" not in section.text
        deeper=section.find("a",string="Explore deeper in Search Discovery")["href"]
        assert source in deeper and client.get(deeper).status_code==200
        csv_file=client.get(section.select_one("a[href*='ideas_csv']")["href"])
        records=list(csv.DictReader(StringIO(csv_file.content.decode("utf-8-sig"))))
        assert [r["Surface"] for r in records]==["related","autocomplete","paa"]
        assert records[1]["Recorded wording"]=="Red Car Price"


def test_volume_history_gaps():
    from seo_analysis.ui.keyword_routes import volume_history
    def catalog(day,values,locale="fa-IR",provider="QA"):
        return dict(source=dict(provider=provider,locale=locale,observed=f"2026-01-{day:02d}"),
                    rows=[dict(query="red",volume=v,row=i) for i,v in enumerate(values)])
    files=[catalog(1,[0]),catalog(2,[1,2]),catalog(3,[8]),catalog(4,[4]),catalog(4,[3]),
           catalog(5,[None]),catalog(6,[3]),catalog(7,[1]),catalog(8,[5]),catalog(7,[8],"en-US"),
           catalog(7,[4],provider="Other")]
    other = catalog(7,[400])
    other["source"]["device"]="desktop"
    files.append(other)
    result=volume_history(files[7]["source"],enumerate(files),["red"])["red"]
    assert [r["status"] for r in result]==["Measured","Multiple rows","Measured","Multiple catalogs",
                                          "Unknown volume","Measured","Measured"]
    assert [r["delta"] for r in result]==[None]*6+[-2]
