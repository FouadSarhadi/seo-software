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


def test_sensor_stable_baseline_and_coverage(tmp_path):
    bundle=ObservationBundle.model_validate_json((DOCS/"sensor-history.json").read_bytes())
    days=scopes_for(bundle)[0]["google","IR","fa","mobile",10]
    data=panel_model(days,dict(threshold="45"))
    early,changed,partial=data["timeline"][-3:]
    assert early["baseline"] is None
    assert (changed["baseline"],changed["delta"],changed["matched"])==(0,50,50)
    assert partial["baseline"] is None and partial["delta"] is None
    assert partial["value"]==50 and partial["matched"]==0 and partial["alert"]
    assert partial["shared"]==1 and partial["union"]==2
    gap=panel_model({k:v for k,v in days.items() if k!="2026-01-08"},dict(day="2026-01-09"))
    assert gap["reading"]["gap"]==2 and gap["reading"]["baseline"] is None
    term=next(iter(days["2026-01-10"]))
    last=days["2026-01-10"][term]
    days["2026-01-10"][term]=last.model_copy(update={"results":[last.results[0].model_copy(update={"rank":3})]})
    assert panel_model(days,{})["reading"]["matched"] is None
    ws=studio_workspace(tmp_path)
    history=History(ws)
    history.add_project("QA")
    rid=save_bundle(history,"QA",bundle)
    args=dict(project="QA",dataset=rid,day="2026-01-09")
    with TestClient(create_studio(ws),base_url=ORIGIN,headers={"Origin":ORIGIN}) as c:
        page=BeautifulSoup(c.get("/seo/sensor",params=args).text,"html.parser")
        rows=page.select("table[aria-label='Sensor deviations'] tbody tr")
        assert len(rows)==10 and "50.0 pp" in rows[-2].text
        response=c.get("/seo/sensor",params=dict(args,download=1))
        row,=csv.DictReader(StringIO(response.content.decode("utf-8-sig")))
        assert float(row["Deviation pp"])==50 and row["Shared slots"]=="2"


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
        def exported(path,**params):
            content=c.get("/seo/"+path,params=dict(project="QA",download=1,**params))
            assert content.status_code==200
            return list(csv.DictReader(StringIO(content.content.decode("utf-8-sig"))))
        uncited=exported("sources-overview",dataset=ai,uncited=1,brands="Atlas | Atlas Bikes")
        assert len(uncited)==1 and uncited[0]["Denominator"]=="3" and uncited[0]["ID"]=="answer-0"
        selected=dict(dataset=rid,category="Cars",terms="red car\nblue car",threshold="65")
        reading,=exported("sensor",**selected)
        assert reading["Eligible"]=="2" and reading["Excluded"]=="1" and reading["Alert"]=="True"
        assert reading["Previous capture"]=="old" and reading["Capture"]=="both"
        rivals=exported("semrush-rank",**selected)
        assert rivals[0]["Previous place"]=="1" and rivals[0]["Category"]=="Cars"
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
                                          target="a.test",rivals="https://b.test/item" if report=="keyword-gap" else "b.test",
                                          match1="url" if report=="keyword-gap" else "",q="red"))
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
            if report=="keyword-gap":
                assert saved["params"]["match1"]=="url"
            assert (jobs.root/saved["last_file"]).read_bytes()==manual[report]
        history.set_archived(rid,True)
        jobs.tick(utcnow()+timedelta(days=8))
        assert all(jobs.views("QA",r)[0]["error"] for r in REPORTS)
        assert len(list(jobs.root.glob("*.csv")))==len(REPORTS)


def test_w7_panel_membership_alert_and_ties():
    days=scopes_for(BUNDLE)[0]["google","IR","fa","mobile",10]
    opts=dict(category="Cars",terms="red car\nblue car",threshold="65")
    data=panel_model(days,opts)
    assert data["omitted"]=={"blue car":["2026-01-01"]}
    assert data["alert_days"]==["2026-01-02"]
    assert data["changes"][0]["entered"]==2 and data["changes"][0]["replaced"]==0
    assert data["timeline"][1]["value"]==pytest.approx(200/3)
    single=panel_model(days,opts|{"start":"2026-01-02"})
    assert len(single["panel"])==2 and not single["alert_days"]
    assert data["fingerprint"]!=single["fingerprint"]
    assert not panel_model(days,opts|{"threshold":"67"})["alert_days"]
    for bad in (dict(category="No queries"),dict(threshold="nan"),dict(start=max(days),end=min(days))):
        with pytest.raises(ValueError):
            panel_model(days,bad)
    # Three distinct winners each earn one point and share first place.
    day=max(days)
    tied=panel_model({day:{k:days[day][k] for k in ["red bike","blue car","green"]}}, {})
    assert [r["place"] for r in tied["ranking"]]==[1,1,1]
    assert all(r["score"]==1 for r in tied["ranking"])
    green=days[day]["green"]
    third=green.model_copy(update={"results":[green.results[0].model_copy(update={"rank":2})]})
    sample={day:{"red bike":days[day]["red bike"],"blue car":days[day]["blue car"],"green":third}}
    assert [r["place"] for r in panel_model(sample,{})["ranking"]]==[1,1,3]


def test_paired_answer_evidence(tmp_path):
    ws=studio_workspace(tmp_path)
    history=History(ws)
    history.add_project("QA")
    with TestClient(create_studio(ws),base_url=ORIGIN,headers={"Origin":ORIGIN}) as c:
        root="/seo/sources-overview"
        token=BeautifulSoup(c.get(root+"?project=QA").text,"html.parser").select_one("[name=token]")["value"]
        response=c.post("/seo/panels/answers",data=dict(project="QA",token=token),
                        files={"file":("a.json",(DOCS/"w7-answers.json").read_bytes())})
        args=dict(project="QA",dataset=response.url.params["dataset"],brands="Atlas Bikes | Atlas Cycles")
        page=BeautifulSoup(c.get(root,params=args).text,"html.parser")
        link=page.select_one("table[aria-label='Dated prompt evidence'] a")
        drill=BeautifulSoup(c.get(link["href"]).text,"html.parser")
        assert "Answer evidence" in drill.select_one("#answers").text and "1" in drill.select_one("#answers").text
        data=c.get(page.find("a",string="Export paired answers")["href"])
        assert data.status_code==200
        records=list(csv.DictReader(StringIO(data.content.decode("utf-8-sig"))))
        assert [r["ID"] for r in records]==["answer-0","answer-3"]
        assert all(r["Mentions"]=='["Atlas Bikes"]' and r["Cited domains"]=="[]" for r in records)


def test_w7_alias_and_prompt_repeats():
    rows=parse_answers((DOCS/"w7-answers.json").read_bytes())
    opts=dict(brands="Atlas Bikes | Atlas Cycles\nRiver Cycles")
    result=answers_model(rows,opts)
    assert result["counts"]=={"Atlas Bikes":3,"River Cycles":1}
    assert result["associated"]["Atlas Bikes"]=={"review.test":1}
    assert result["no_source"]["Atlas Bikes"]==2
    group,=result["comparisons"]
    assert [s["day"] for s in group["snapshots"]]==["2026-02-01","2026-02-04"]
    assert all(s["mentions"]["Atlas Bikes"]==1 and not s["cited"] for s in group["snapshots"])
    extra=dict(rows[3],id="second",observed_at="2026-02-05T01:00:00+03:30",citations=rows[1]["citations"])
    comparison,=answers_model([*rows,extra],opts)["comparisons"]
    last=comparison["snapshots"][-1]
    assert last["n"]==2 and last["domains"]=={"atlas.test":1} and last["cited"]==1
    assert not answers_model(rows,opts|dict(end="2026-02-03"))["comparisons"]
    assert result["uncited"]==2
    assert sorted(r["n"] for r in result["series"])==[1,1,2]
    assert len(dict(result["citations"])["atlas.test"])==1
    assert len(result["urls"])==3
    assert len(answers_model(rows,opts|dict(uncited="1"))["answers"])==2
    with pytest.raises(ValueError):
        answers_model(rows,dict(brands="Atlas | Atlas Bikes\natlas"))
