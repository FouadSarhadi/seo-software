from contextlib import contextmanager
import csv
import pytest
from io import StringIO
from time import monotonic, sleep

from bs4 import BeautifulSoup
from fastapi.testclient import TestClient

from seo_analysis.connectors import ga4, search_console
from seo_analysis.connectors.google import GoogleConnection
from seo_analysis.storage.history import History
from seo_analysis.storage.keyword_store import KeywordStore
from seo_analysis.ui.studio import create_studio, studio_workspace
from seo_analysis.ui.owned_sync import collect

ORIGIN = "http://127.0.0.1:8766"
PAGE = "/seo/organic-traffic-insights?project=Site"


@pytest.mark.parametrize("from_dashboard",[False,True])
def test_sync_and_drilldown(tmp_path, monkeypatch,from_dashboard):
    ws = studio_workspace(tmp_path)
    history = History(ws)
    history.add_project("Site")
    history.add_project("Other")
    store = KeywordStore(history)
    store.create_list("Site", "Ideas", "IR")
    connections = {"gsc":"sc-domain:example.test","ga4":"properties/123"}
    calls = []

    @contextmanager
    def session(connection):
        yield connections[connection.service], object()

    def connect(connection, client_file, choose):
        assert client_file=="fixture"
        identity = connections[connection.service]
        assert choose({identity: "Test site"}) == identity
        history.set_google_connection(connection.project,connection.service,identity,"Test site")

    def gsc_response(_, method, url, *, json):
        day = json["startDate"]
        calls.append(day)
        dims = json["dimensions"]
        assert day == json["endDate"]
        row = dict(date=day, page="https://example.test/a", query="بیمه")
        if dims == ["date"]:
            assert json["aggregationType"] == "byProperty"
        return {"rows":[dict(keys=[row[k] for k in dims], clicks=10 if day.endswith("01") else 5,
                             impressions=100,position=2.5)]}

    def ga_response(_,method,url,*,json):
        calls.append("GA")
        filters = json["dimensionFilter"]["andGroup"]["expressions"]
        assert {f["filter"]["fieldName"] for f in filters} >= {"sessionSource","sessionMedium"}
        return {"rows":[{"dimensionValues":[{"value":"/a"}],
                          "metricValues":[{"value":"12"},{"value":"1"}]}],
                "rowCount":1,"dimensionHeaders":[{"name":ga4.DIMENSION}],
                "metricHeaders":[{"name":"sessions"},{"name":"keyEvents"}],
                "metadata":{"timeZone":"Asia/Tehran"}}

    monkeypatch.setattr(GoogleConnection,"connect",connect)
    monkeypatch.setattr(GoogleConnection,"session",session)
    monkeypatch.setattr(search_console,"google_json",gsc_response)
    monkeypatch.setattr(ga4,"google_json",ga_response)
    with TestClient(create_studio(ws),base_url=ORIGIN) as c:
        def dom(url):
            response=c.get(url)
            assert response.status_code==200,response.text
            return BeautifulSoup(response.content,"html.parser")

        token=dom(PAGE).select_one("[name=token]")["value"]
        def post(url,**data):
            resp=c.post(url,data=dict(token=token,project="Site",**data),
                        headers={"Origin":ORIGIN},follow_redirects=False)
            assert resp.status_code==303,resp.text
            return resp.headers["location"]

        def wait(url, needle):
            deadline=monotonic()+15
            while monotonic()<deadline:
                doc=dom(url)
                if needle in doc.text:
                    return doc
                sleep(.05)
            raise AssertionError(doc.text)

        for service,prop in connections.items():
            path="/tools/search-traffic/connect/"+service
            on_board=from_dashboard and service=="gsc"
            route=dict(dashboard="1") if on_board else {}
            location=post(path,client_file='"fixture"',**route)
            assert location.startswith("/seo/dashboard" if on_board else "/seo/organic-traffic-insights")
            if on_board:
                assert c.get(location.replace("project=Site","project=Other")).status_code==404
            choice=wait(location,"Use property")
            location=post(path+"/choose",job=choice.select_one("[name=job]")["value"],property_id=prop)
            connected=wait(location,"Sync GSC" if on_board else "Connected to")
            if on_board:
                assert connected.select_one("#gsc-setup [name=binding]")["value"]==prop
            fields=dict(start="2026-01-01",end="2026-01-02",binding=prop,origin="https://example.test")
            result=post("/seo/insights/sync",service=service,**fields,**route)
            if on_board:
                imported=wait(result,"Sync complete.")
                assert [a["data-gsc-trend"] for a in imported.select("[data-gsc-trend]")] == [
                    "clicks","impressions","ctr","position"]
                assert "-5 clicks" in imported.select_one(".recovery").text
                assert c.post("/seo/insights/sync",headers={"Origin":ORIGIN},data=dict(
                    token=token,project="Site",service="gsc",dashboard="1",binding="wrong")).status_code==409
            else:
                wait(PAGE,"Open completed snapshot")
            progress={}
            collect(history,"Site",service,fields,progress)
            assert progress["reused"]==progress["total"]
        assert len(calls)==10
        overview = dom("/seo/dashboard?project=Site")
        comparison = overview.select_one(".recovery")
        assert "-5 clicks" in comparison.text and "12 sessions" in comparison.text
        assert "Asia/Tehran" in comparison.text and "properties/123" in comparison.text
        assert dom(comparison.select_one("a.metric-point")["href"]).select_one("[name=terms]")["value"] == "بیمه"
        scoped=PAGE+"&start=2026-01-02&end=2026-01-02"
        doc=dom(scoped)
        assert "sort=decline" in doc.select_one("section[aria-label='Daily Search Console clicks'] a")["href"]
        row=doc.select_one("#search-performance tbody tr")
        assert [x.text for x in row.select("td")[1:]]==["5","-5","100","5.0","2.5","12.0","1.0"]
        query=dom(row.a["href"])
        assert query.select_one("[name=terms]")["value"]=="بیمه"
        assert "Sessions" not in query.select_one("#search-performance thead").text
        source=query.select_one("form[action='/seo/insights/save'] [name=source]")["value"]
        assert c.get("/seo/organic-traffic-insights?project=Other&source="+source).status_code==404
        post("/seo/insights/save",terms="بیمه",source=source,list="Ideas")
        assert store.members("Site","Ideas")[0]["term"]=="بیمه"
        assert "15" in dom("/seo/dashboard?project=Site").text
        exported=c.get(scoped+"&export=1").content.decode("utf-8-sig")
        assert list(csv.DictReader(StringIO(exported)))[0]["sessions"]=="12.0"

        store.create_campaign("Site", dict(name="Monitor", host="example.test", start="2026-01-01",
                              device="mobile", engine="google", market="IR", language="fa", collector="manual"))
        for _ in range(2):
            post("/seo/insights/save", terms=query.select_one("[name=terms]")["value"],
                 source=source, list="Ideas", campaign="Monitor")
        assert len(store.tracked("Site","Monitor")) == 1
        assert "Sessions" not in dom(scoped+"&ga4_source=off").select_one("#search-performance tbody").text
        with pytest.raises(ValueError, match="Stopped"):
            collect(history,"Site","ga4",fields,{"stop":True})
        pinned=doc.select_one("select[name=ga4_source] option[selected]")["value"]
        history.set_google_connection("Site","ga4","properties/789","Other")
        historical=scoped+"&ga4_source="+pinned
        assert "different property from the current connection" in dom(historical).text
        assert "12.0" not in dom(historical).select_one("#search-performance tbody").text
        handoff=c.get(historical+"&export=1")
        assert handoff.status_code==200
        assert all(not row["sessions"] for row in csv.DictReader(StringIO(handoff.content.decode("utf-8-sig"))))
        with pytest.raises(ValueError, match="Connection changed"):
            collect(history,"Site","ga4",fields,{})
        assert "12.0" not in dom(scoped).select_one("#search-performance tbody").text


def test_disjoint_dates():
    from seo_analysis.ui.insights import report
    data = dict(source=dict(period_start="2026-01-01",observed="2026-01-02",search_type="web"))
    ga = dict(source=dict(period_start="2026-02-01",observed="2026-02-02",channel="google / organic",
                          landing_origin="https://example.test"),
              landing=[dict(date="2026-02-01",url="/a",sessions=7)])
    view = report(data,ga,None,None,"","",False)
    assert not view["comparable"] and view["ga_total"] == 7
    assert view["ga_start"] == "2026-02-01"
