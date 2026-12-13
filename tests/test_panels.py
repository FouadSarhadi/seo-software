from datetime import timedelta
import csv
from io import StringIO
from pathlib import Path

from bs4 import BeautifulSoup
from fastapi.testclient import TestClient
import pytest

from seo_analysis.research.observation_bundle import ObservationBundle
from seo_analysis.research.panels import answers_model, parse_answers, panel_model, scopes_for
from seo_analysis.storage.exports import utcnow
from seo_analysis.storage.history import History
from seo_analysis.ui.seo_reports import save_bundle
from seo_analysis.ui.studio import create_studio, studio_workspace

DOCS = Path(__file__).parents[1]/"docs/seo-workspace"
ORIGIN = "http://127.0.0.1:8766"
RAW = (DOCS/"example-answers.json").read_bytes()
BUNDLE = ObservationBundle.model_validate_json((DOCS/"example-competition.json").read_bytes())


def test_independent_measures():
    rows = parse_answers(RAW)
    sample = answers_model(rows,dict(brands="Atlas Bikes\nRiver Cycles",site="atlas.test"))
    assert sample["counts"]=={"Atlas Bikes":2,"River Cycles":1}
    cited, = sample["answers"]
    assert not cited["mentions"] and sample["total"]==3 and len(cited["citations"])==2
    assert len(dict(sample["citations"])["atlas.test"])==1
    with pytest.raises(ValueError):
        parse_answers(RAW.replace(b"answer-1",b"answer-0"))
    groups,_,excluded = scopes_for(BUNDLE)
    assert sum(excluded.values())==1
    days = groups["google","IR","fa","mobile",10]
    data = panel_model(days,{})
    assert data["panel"]==["red car"]
    assert data["timeline"][0]["value"] is None
    assert data["timeline"][1]["value"]==pytest.approx(200/3)
    assert [(r["host"],r["score"]) for r in data["ranking"]]==[("b.test",1),("a.test",0.5)]
    assert not panel_model(days,dict(q="green"))["panel"]


def test_reports_and_jobs(tmp_path):
    ws=studio_workspace(tmp_path)
    history=History(ws)
    history.add_project("QA")
    history.add_project("Empty")
    rid=save_bundle(history,"QA",BUNDLE)
    app=create_studio(ws)
    with TestClient(app,base_url=ORIGIN,headers={"Origin":ORIGIN}) as c:
        def dom(resp):
            assert resp.status_code==200,resp.text[:400]
            return BeautifulSoup(resp.text,"html.parser").main

        root="/seo/sources-overview"
        token=dom(c.get(root+"?project=QA")).select_one("[name=token]")["value"]
        common=dict(token=token,project="QA")
        response=c.post("/seo/panels/answers",data=common,files={"file":("a.json",RAW)})
        ai=response.url.params["dataset"]
        overview=dom(c.get("/seo/dashboard?project=QA"))
        assert [card.text for card in overview.select(".dash-metrics b")][1::2]==["3","2"]
        assert ai in overview.select_one(".dash-metrics a[href*='sources-overview']")["href"]
        assert rid in overview.select_one(".dash-metrics a[href*='organic-rankings']")["href"]
        for link in overview.select(".dash a[href^='/seo/']"):
            dom(c.get(link["href"]))
        assert "33.3%" in dom(response).text
        assert c.get(root+"?project=Empty&dataset="+ai).status_code==404
        assert "SEOquake guide" in dom(c.get("/seo/seoquake?project=QA")).text
        jobs=app.state.exports
        for report in ("sensor","semrush-rank","sources-overview"):
            path="/seo/"+report
            args=dict(project="QA",dataset=ai if report=="sources-overview" else rid)
            if report=="sources-overview":
                args.update(brands="Atlas Bikes",site="atlas.test")
            page=dom(c.get(path,params=args))
            if report=="sensor":
                assert "66.67%" in page.text
            if report=="semrush-rank":
                assert "0.5" in page.text
            request=dict(args,token=token,report=report,days=1,name="Example")
            dom(c.post("/seo/panels/view",data=request))
            view,=jobs.views("QA",report)
            assert not jobs.views("Empty",report)
            manual=c.get(path,params=dict(args,download=1)).content
            assert list(csv.DictReader(StringIO(manual.decode("utf-8-sig"))))
            jobs.tick()
            view,=jobs.views("QA",report)
            assert (jobs.root/view["last_file"]).read_bytes()==manual
            jobs.tick()
            assert jobs.views("QA",report)[0]["last_file"]==view["last_file"]
            dom(c.post("/seo/panels/view",data=dict(common,report=report,remove=view["id"])))
            assert not jobs.views("QA",report)
        jobs.tick(utcnow()+timedelta(days=2))
        assert len(list(jobs.root.glob("*.csv")))==3


def test_competitive_views_survive_restart(tmp_path):
    from seo_analysis.ui.competitive import REPORTS

    ws=studio_workspace(tmp_path)
    history=History(ws)
    history.add_project("QA")
    rid=save_bundle(history,"QA",BUNDLE)
    app=create_studio(ws)
    manual={}
    with TestClient(app,base_url=ORIGIN,headers={"Origin":ORIGIN}) as c:
        for report in REPORTS:
            path="/seo/"+report
            result=c.get(path,params=dict(project="QA",dataset=rid,focus_capture="both",
                                          target="a.test",rivals="b.test",q="red"))
            page=BeautifulSoup(result.text,"html.parser")
            form=page.select_one('form[action="/seo/panels/view"]')
            fields={i["name"]:i["value"] for i in form.select("input[type=hidden]")}
            response=c.post("/seo/panels/view",data=dict(fields,name="Red",days=7))
            assert response.status_code==200 and "Saved views" in response.text
            manual[report]=c.get(page.select_one('a[href*="download=1"]')["href"]).content
    reopened=create_studio(ws)
    with TestClient(reopened,base_url=ORIGIN):
        jobs=reopened.state.exports
        jobs.tick()
        for report in REPORTS:
            saved,=jobs.views("QA",report)
            assert saved["params"]["q"]=="red"
            assert (jobs.root/saved["last_file"]).read_bytes()==manual[report]
        history.set_archived(rid,True)
        jobs.tick(utcnow()+timedelta(days=8))
        assert all(jobs.views("QA",r)[0]["error"] for r in REPORTS)
        assert len(list(jobs.root.glob("*.csv")))==len(REPORTS)
