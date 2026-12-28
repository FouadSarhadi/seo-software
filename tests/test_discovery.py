import csv
from io import StringIO

from bs4 import BeautifulSoup
from fastapi.testclient import TestClient
import pytest

from seo_analysis.research.discovery import parse, replay
from seo_analysis.storage.history import History
from seo_analysis.storage.keyword_store import KeywordStore
from seo_analysis.ui.studio import create_studio, studio_workspace
from seo_analysis.ui.seo_reports import save_bundle, publish
from seo_analysis.ui.dashboard import TOOL, FILE
from test_keyword_workspace import make_bundle, TERM

CSV = """parent,child,surface,state
car,car red,related,observed
car,car blue,related,observed
car red,car,related,observed
car blue,car red,related,observed
car red,car price,related,observed
car blue,car price,related,observed
car price,car price today,related,observed
car price today,,related,empty
car,jaguar,related,observed
other,car price,related,observed
car,car questions,paa,observed
"""


def test_graph_replay():
    rows = parse(CSV)
    result = replay(rows,"car",mode="auto")
    ideas = {i["term"]:i for i in result["ideas"]}
    assert result["accepted"] == 4
    assert len(ideas["car price"]["parents"]) == 3
    assert ideas["car price today"]["coverage"] == "empty"
    assert ideas["jaguar"]["status"] == "Review"
    assert ideas["jaguar"]["coverage"] == "uncollected"
    assert len(result["trail"]) == 4
    assert replay(rows,"car",surface="paa")["accepted"] == 1
    assert replay(rows,"car",keep={"10"})["accepted"] == 3
    assert replay(rows,"car",mode="auto",goal=2)["accepted"] == 2
    assert replay(rows,"car",mode="auto",budget=1)["reason"] == "Lookup cap"
    assert replay(rows,"car",mode="auto",prune={"2","5"})["accepted"] == 3
    assert replay(rows,"car",existing=["car red"])["accepted"] == 1
    assert replay(parse("parent,child\nخرید,خريد كتاب\nخرید,خرید کتاب"),"خرید")["accepted"] == 1
    with pytest.raises(ValueError):
        parse("parent,child,state\na,b,empty")


def test_persian_relevance_on_labelled_sample():
    from pathlib import Path

    sample = (Path(__file__).parents[1]/"docs/seo-workspace/sample-labels.csv").read_text("utf-8-sig")
    labels = list(csv.DictReader(StringIO(sample)))
    seed = labels[-1]["seed"]
    useful = {r["child"] for r in labels if r["seed"]==seed and r["useful"]=="1"}
    rows = parse(sample)
    assert replay(rows,seed,mode="auto")["accepted"]==5
    result = replay(rows,seed,mode="auto",relevance="focused")
    assert {i["term"] for i in result["ideas"] if i["counted"]}==useful
    assert {parent for parent,_ in result["trail"][1:]}<=useful


def test_focused_relevance_preserves_review_and_limits():
    rows = parse("""parent,child
car insurance,car price
car insurance,car cover
car insurance,how much is insurance for a car?
car insurance,car insurance costs
car price,car insurance comparison
car cover,car insurance guide
""")
    def focus(**options):
        return replay(rows,"car insurance",relevance="focused",mode="auto",**options)
    result=focus(goal=2)
    assert [i["term"] for i in result["ideas"] if i["counted"]]==[
        "how much is insurance for a car?","car insurance costs"]
    assert result["ideas"][0]["why"]=="Missing seed words: insurance"
    assert focus(keep={"3"})["accepted"]==4
    assert focus(keep={"3"},exclude="cover")["accepted"]==2
    assert focus(keep={"3"},prune={"3"})["accepted"]==2
    assert focus(keep={"3"},existing=["car cover"])["accepted"]==2
    assert focus(include="costs")["accepted"]==1
    with pytest.raises(ValueError):
        replay(rows,"car insurance",relevance="unknown")


def test_discovery_ui(tmp_path):
    ws = studio_workspace(tmp_path)
    history = History(ws)
    history.add_project("A")
    history.add_project("B")
    store = KeywordStore(history)
    store.create_list("A","Ideas","IR")
    save_bundle(history,"A",make_bundle())
    origin = "http://127.0.0.1:8766"
    with TestClient(create_studio(ws),base_url=origin,headers={"Origin":origin}) as c:
        path = "/seo/search-discovery"
        first = BeautifulSoup(c.get(path+"?project=A").text,"html.parser")
        token = first.select_one("[name=token]")["value"]
        fields = dict(project="A",token=token,observed="2026-01-01",engine="Google",language="fa",device="mobile",market="IR")
        result = c.post("/seo/discovery/import",data=fields,files={"file":("a.csv",CSV)})
        assert result.status_code==200, result.text[:300]
        rid = result.url.params["source"]
        assert c.get(path+"?project=B&source="+rid).status_code==404
        args = dict(token=token,project="A",source=rid,mode="auto",seed="car",pick="6")
        meta = dict(property="example.ir", period_start="2026-01-01", observed="2026-01-02")
        gsc = publish(history,"A","sample",TOOL,FILE,dict(source=meta,queries=[
                      dict(query="car price", clicks=0, impressions=16)]),meta,{})
        bookmark = c.post(path,data=dict(args,op="bookmark",gsc=gsc,keep="10"))
        assert "0 / 16" in bookmark.text and "Analyst approved" in bookmark.text
        assert c.get(str(bookmark.url).replace("project=A","project=B")).status_code == 404
        assert "added to the project brief" in c.post(path,data=dict(args,op="brief")).text
        assert history.brief_items("A")[0]["query"] == "car price"
        exported = c.post(path,data=dict(args,op="selected"))
        rows = list(csv.DictReader(StringIO(exported.content.decode("utf-8-sig"))))
        assert {r["Parent"] for r in rows} == {"car red","car blue","other"}
        assert "1 added" in c.post(path,data=dict(args,op="save",list="Ideas")).text
        assert store.members("A","Ideas")[0]["term"]=="car price"
        pinned = c.post(path,data=dict(args,revision=bookmark.url.params["revision"],op="selected"))
        assert "Included" in pinned.text
        assert "Unmeasured" in c.get("/seo/keyword-overview?project=A&term=car").text
        response = c.get("/seo/keyword-overview",params=dict(project="A",term=TERM,market="IR"))
        assert "Capture history" in response.text and "WORLDWIDE" in response.text
        store.add("A","Ideas",[(TERM,"")])
        store.create_campaign("A",dict(name="Test",host="example.ir",engine="Google",language="fa",
                              collector="Fixture",market="IR",device="desktop",start="2026-12-01"))
        store.track("A","Ideas","Test",[TERM,"car price"],"2026-12-01")
        result = c.get("/seo/position-tracking?project=A&through=2026-12-07&competitor=www.example.ir")
        assert "www.example.ir" in result.text and "Different market" in result.text
        assert "Missing" in result.text and "Outside depth" in result.text
        fields.update(report="keyword-magic-tool-2-0",provider="Local fixture",locale="fa-IR")
        result = c.post("/seo/discovery/import",data=fields,files={"file":("b.csv","Keyword,Volume\ncar price,12\n")})
        assert result.status_code==200 and "car price" in result.text, result.text[:300]


def test_persian_branch_to_campaign(tmp_path):
    from pathlib import Path

    sample = (Path(__file__).parents[1]/"docs/seo-workspace/r3-persian.csv").read_bytes()
    rows = parse(sample.decode())
    seed, first, second, third = [rows[n]["child"] for n in (2,0,3,6)]
    result = replay(rows,seed,goal=3,budget=3,mode="auto")
    assert result["reason"]=="Goal reached"
    assert [i["term"] for i in result["ideas"] if i["counted"]]==[first,second,third]
    assert result["spellings"][first]==[rows[1]["child"],first]
    assert replay(rows[:4],seed,mode="auto",fold_parents=False)["accepted"]==1
    assert replay(rows[:4],seed,mode="auto")["accepted"]==2
    assert replay(rows,seed,mode="auto",existing=[third])["accepted"]==2
    ws=studio_workspace(tmp_path)
    history=History(ws)
    history.add_project("Books")
    store=KeywordStore(history)
    store.create_list("Books","Reading","IR")
    origin="http://127.0.0.1:8766"
    with TestClient(create_studio(ws),base_url=origin,headers={"Origin":origin}) as c:
        path="/seo/search-discovery"
        page=BeautifulSoup(c.get(path+"?project=Books").content,"html.parser")
        base=dict(project="Books",token=page.select_one("[name=token]")["value"])
        fields=dict(base,observed="2026-01-01",engine="Google",language="fa",device="mobile",market="IR")
        imported=c.post("/seo/discovery/import",data=fields,files={"file":("a.csv",sample)})
        args=dict(base,source=imported.url.params["source"],seed=seed,mode="auto",goal=3,budget=3,pick="5",relevance="focused")
        pinned=c.post(path,data=dict(args,op="bookmark"))
        assert "Recorded as" in pinned.text
        assert BeautifulSoup(pinned.content,"html.parser").select_one('[name=relevance] option[selected]')["value"]=="focused"
        assert c.post(path,data=dict(args,op="brief")).is_success
        assert history.brief_items("Books")[0]["query"]==second
        saved=c.post(path,data=dict(args,op="save",list="Reading"))
        link=BeautifulSoup(saved.content,"html.parser").find("a",string="Open Reading to choose terms for tracking")
        assert second in c.get(link["href"]).text
        assert store.members("Books","Reading")[0]["term"]==second
        assert c.post("/seo/keywords/create-campaign",data=dict(base,name="Iran",host="example.ir",engine="Google",
                      market="IR",language="fa",device="mobile",collector="Fixture",start="2026-01-01")).is_success
        assert c.post("/seo/keywords/track",data=dict(base,list="Reading",campaign="Iran",term=second)).is_success
        assert store.tracked("Books","Iran")[0]["term"]==second
        assert "Recorded as" in c.get(pinned.url).text
        from seo_analysis.research.observation_bundle import payload_digest
        bundle = make_bundle()
        captures = [item.model_copy(update={"query":second}) for item in bundle.captures]
        save_bundle(history,"Books",bundle.model_copy(update=dict(captures=captures,captures_sha256=payload_digest(captures))))
        tracked=c.get("/seo/position-tracking?project=Books&campaign=Iran&through=2026-12-03")
        cells=BeautifulSoup(tracked.content,"html.parser").select('table[aria-label="Daily organic rankings"] td[data-state]')
        assert cells[-1].a.text.strip()=="1" and "mobile" in cells[-1].a["href"]
        assert not cells[-2].a
        acquire = "/seo/discovery/catalog"
        assert c.post(acquire,data=dict(args,project="Elsewhere")).status_code==404
        empty = c.post(acquire,data=dict(args,seed="unknown"))
        assert empty.url.path==path and "catalog" not in empty.url.params
        search = c.post(acquire,data=args)
        assert search.status_code==200 and search.url.path=="/seo/keyword-magic-tool",search.text[:240]
        catalog = search.url.params["catalog"]
        def basket(response):
            return BeautifulSoup(response.content,"html.parser").select("form[data-basket] input[name=row]")
        picks = basket(search)
        assert {r["aria-label"] for r in picks}=={"Select "+t for t in (first,second,third)}
        for field,value in (("device","desktop"),("region","US"),("language","en")):
            wrong = c.get(search.url.copy_set_param(field,value))
            assert not basket(wrong) and "Check the device" in wrong.text
        submit = dict(base,catalog=catalog,row=[p["value"] for p in picks],new_list="Shortlist")
        send = "/seo/keywords/save-catalog"
        assert c.post(send,data=dict(submit,row=["99999"])).status_code==400
        shortlisted = c.post(send,data=submit)
        assert shortlisted.url.path=="/seo/saved-keywords" and shortlisted.url.params["list"]=="Shortlist"
        members = store.members("Books","Shortlist")
        assert len(members)==3 and all(m["source_run"]==catalog and m["source_ref"] for m in members)
        assert c.post(send,data=submit).status_code==400
        saved_page = BeautifulSoup(c.get(shortlisted.url).content,"html.parser")
        assert first in saved_page.text
        back = c.get(saved_page.find("a",string="Open keyword source")["href"])
        assert back.url.params["catalog"]==catalog and args["source"] in back.text
        assert seed in back.text
