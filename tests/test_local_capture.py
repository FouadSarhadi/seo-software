from datetime import datetime, timezone
from pathlib import Path

from bs4 import BeautifulSoup
from fastapi.testclient import TestClient
import pytest

from seo_analysis.research.local_capture import extract, reviewed
from seo_analysis.storage.history import History
from seo_analysis.ui.studio import create_studio, studio_workspace

RAW = (Path(__file__).parents[1]/"docs/seo-workspace/sample-google.html").read_bytes()
NOW = datetime(2026,1,2,12,tzinfo=timezone.utc)
FIELDS = dict(target="a.test",market="IR",effective="IR",location="Test city",language="fa",
              device="mobile",observed="2026-01-02T10:00:00+03:30",depth="2",confirm="yes",
              query0="red car",urls0="https://b.test/item\nhttps://a.test/item",
              related0="red car price\nred car guide",state0="observed")


def test_dated_reference():
    page = extract(RAW)
    assert page["urls"]==FIELDS["urls0"].splitlines()
    assert page["related"]==FIELDS["related0"].splitlines()
    assert extract(RAW.replace(b"red car", "\u062e\u0648\u062f\u0631\u0648".encode()))["query"]=="\u062e\u0648\u062f\u0631\u0648"
    for bad in [b"offline",RAW+b'<form id="captcha-form"></form>']:
        with pytest.raises(ValueError):
            extract(bad)
    for change in [dict(effective="US"),dict(observed="2025-01-01T00:00:00Z"),
                   dict(observed="2027-01-01T00:00:00Z"),dict(observed="2026-01-02"),
                   dict(depth="1"),dict(confirm=""),dict(state0="failed")]:
        with pytest.raises(ValueError):
            reviewed(FIELDS|change,[page],NOW)
    for urls,status in [("", "failed"),("https://b.test/item","partial"),(FIELDS["urls0"],"complete")]:
        bundle,data = reviewed(dict(FIELDS,urls0=urls,related0="",state0="failed"),[page],NOW)
        assert bundle.captures[0].status==status and data["rows"][0]["state"]=="failed"


def test_rehearsal(tmp_path):
    ws=studio_workspace(tmp_path)
    history=History(ws)
    history.add_project("QA")
    history.add_project("Other")
    origin="http://127.0.0.1:8766"
    with TestClient(create_studio(ws),base_url=origin,headers={"Origin":origin}) as c:
        home="/seo/search-discovery?project=QA"
        token=BeautifulSoup(c.get(home).text,"html.parser").select_one("[name=token]")["value"]
        common=dict(token=token,project="QA")
        for force,hits in [("",0),("",1),("1",0)]:
            p=c.post("/seo/discovery/preview",data=dict(common,force=force),files={"pages":("a.html",RAW)})
            assert p.status_code==200 and f"{hits} cached pages" in p.text
        ticket=BeautifulSoup(p.text,"html.parser").select_one("[name=ticket]")["value"]
        fields=dict(FIELDS,**common,ticket=ticket,historical="on")
        url="/seo/discovery/collect"
        assert c.post(url,data=dict(fields,project="Other")).status_code==404
        assert c.post(url,data=dict(fields,effective="US")).status_code==400
        assert not history.list_runs("QA")
        first=c.post(url,data=fields)
        assert first.status_code==200 and "red car guide" in first.text
        assert c.post(url,data=fields).url==first.url
        assert len(history.list_runs("QA"))==2
        link=BeautifulSoup(first.text,"html.parser").find("a",string="Open in Sensor")
        assert "2026-01-02" in c.get(link["href"]).text
        later=dict(fields,baseline=first.url.params["source"],observed="2026-01-03T10:00:00+03:30",
                   urls0="https://b.test/item\nhttps://c.test/item")
        assert c.post(url,data=dict(later,device="desktop")).status_code==400
        second=c.post(url,data=later)
        sensor=BeautifulSoup(second.text,"html.parser").find("a",string="Open in Sensor")
        assert "50.0%" in c.get(sensor["href"]).text
        dated=BeautifulSoup(second.text,"html.parser").find("a",string="Open dated SERP")
        assert "c.test" in c.get(dated["href"]).text
    with TestClient(create_studio(ws),base_url=origin) as c:
        assert "red car guide" in c.get(str(first.url)).text


def test_manual_and_multiple_pages(tmp_path):
    ws=studio_workspace(tmp_path)
    history=History(ws)
    history.add_project("QA")
    origin="http://127.0.0.1:8766"
    with TestClient(create_studio(ws),base_url=origin,headers={"Origin":origin}) as c:
        home="/seo/search-discovery?project=QA"
        token=BeautifulSoup(c.get(home).text,"html.parser").select_one("[name=token]")["value"]
        common=dict(token=token,project="QA")
        for files in [[("pages",("",b""))],
                      [("pages",("first.html",RAW)),("pages",("next.html",RAW.replace(b"red car",b"red car guide")))]]:
            res=c.post("/seo/discovery/preview",data=common,files=files)
            ticket=BeautifulSoup(res.text,"html.parser").select_one("[name=ticket]")["value"]
            fields=dict(FIELDS,**common,ticket=ticket,historical="on")
            if len(files)==2:
                fields.update(query1="red car guide",related1="red car\nred car cost",state1="observed")
            result=c.post("/seo/discovery/collect",data=fields)
            assert result.status_code==200
            if len(files)==2:
                assert "organic failed" in result.text
                assert c.post("/seo/discovery/collect",data=dict(fields,query1="red car")).status_code==400


def test_follow_up_retains_dated_branches_and_reopens_after_restart(tmp_path):
    ws = studio_workspace(tmp_path)
    history = History(ws)
    history.add_project("QA",website="https://a.test/",search_defaults=("IR","fa"))
    history.add_project("Other")
    origin = "http://127.0.0.1:8766"
    home = "/seo/search-discovery?project=QA"
    preview = "/seo/discovery/preview"
    collect = "/seo/discovery/collect"

    def dom(response):
        assert response.status_code==200, response.text[:200]
        return BeautifulSoup(response.text,"html.parser")

    def manual(**fields):
        response = c.post(preview,data=common | fields,files={"pages":("",b"")})
        return dom(response)

    with TestClient(create_studio(ws),base_url=origin,headers={"Origin":origin}) as c:
        token = dom(c.get(home)).select_one("[name=token]")["value"]
        common = dict(token=token,project="QA")
        fields = FIELDS | common | dict(historical="1",query0="خودرو",related0="خودرو برقی\nقیمت خودرو")
        def save(pre, **kwargs):
            ticket = pre.select_one("[name=ticket]")["value"]
            return c.post(collect,data=fields | dict(ticket=ticket) | kwargs)

        first = save(manual(phrase="خودرو"))
        rid = first.url.params["source"]
        assert dom(first).select_one(".regional-update select option")["value"]=="خودرو برقی"
        assert c.post(preview,data=common | dict(project="Other",baseline=rid),
                      files={"pages":("",b"")}).status_code==404
        pre = manual(baseline=rid,phrase="خودرو برقی")
        for name,value in dict(target="a.test",query0="خودرو برقی",location="Test city",depth="2").items():
            assert pre.select_one(f"input[name={name}]")["value"]==value
        assert pre.select_one("select[name=device] [selected]").text=="mobile"
        changes = dict(baseline=rid,observed="2026-01-03T10:00:00+03:30",
                       query0="خودرو برقی",related0="خودرو\nقیمت خودرو\nخودرو برقی ارزان")
        for bad in [dict(baseline=""),dict(language="en"),dict(location="Other"),dict(target="b.test"),
                    dict(device="desktop"),dict(depth="3"),dict(observed=fields["observed"])]:
            assert save(pre,**(changes | bad)).status_code==400
        second = save(pre,**changes)
        second_id = second.url.params["source"]
        assert "1 earlier query reused" in dom(second).text
        assert save(pre,**changes).url==second.url
        assert dom(second).find("a",string="Open previous session")
        assert "خودرو برقی ارزان" not in dom(c.get(str(first.url))).text
        data = dom(c.get(str(second.url)+"&mode=auto"))
        assert len(data.select("input[name=pick]"))>=3
        magic = c.post("/seo/discovery/catalog",data=common | dict(source=second_id,seed="خودرو"))
        assert "Mixed dates" in dom(magic).text
        assert {r["aria-label"] for r in dom(magic).select("input[name=row]")}=={
            "Select خودرو برقی", "Select قیمت خودرو", "Select خودرو برقی ارزان"}
        failed = save(manual(baseline=second_id),baseline=second_id,observed="2026-01-04T10:00:00+03:30",
                      state0="failed",urls0="",related0="")
        assert "Partial results" in dom(failed).text
        assert "Retry" in dom(failed).text
        assert not dom(failed).select("input[name=pick]")
        assert len(dom(c.get(str(second.url)+"&mode=auto")).select("input[name=pick]"))>=3
        assert save(manual(),market="US",effective="US",observed="2026-01-05T10:00:00Z").status_code==200
        assert save(manual(),query0="other seed",observed="2026-01-06T10:00:00Z").status_code==200

    with TestClient(create_studio(ws),base_url=origin) as c:
        reopened = dom(c.get(home,params={"project":"QA","seed":"خودرو"}))
        assert "Partial results" in reopened.text and "Different scope" in reopened.text
        assert reopened.select_one("select[name=source] option[selected]")["value"]==failed.url.params["source"]
        magic = dom(c.get("/studio/analyze",params=dict(project="QA",query="خودرو")))
        assert [o["value"] for o in magic.select("select[name=source] option")]==[
            failed.url.params["source"],second_id,rid]
        assert not dom(c.get(home+"&device=desktop")).select('.regional-update')
        assert "Historical" in reopened.text


def test_source_age_uses_oldest_block_and_explicit_device():
    from seo_analysis.research.regional import history_options
    actual = dict(market="IR", language="fa", device="mobile", captured=NOW.isoformat())
    old = actual | dict(first_capture="2025-12-01T11:00:00+03:30")
    sources = dict(old=old,recent=actual,other=actual | dict(device="desktop"))
    options = history_options(sources,"IR","fa","mobile",now=NOW)
    assert {k:v["age_label"] for k,v in options.items()}=={"old":"Historical","recent":"Recent"}
