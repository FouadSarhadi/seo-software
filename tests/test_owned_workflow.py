import csv
from io import StringIO
from pathlib import Path

from bs4 import BeautifulSoup
from fastapi.testclient import TestClient
import pytest

from seo_analysis.research.owned import aligned, contains, window
from seo_analysis.research.performance import snapshot
from seo_analysis.storage.history import History
from seo_analysis.storage.keyword_store import KeywordStore
from seo_analysis.ui.dashboard import save
from seo_analysis.ui.insights import report
from seo_analysis.ui.studio import create_studio, studio_workspace


ORIGIN = "http://127.0.0.1:8766"
FIELDS = dict(property="sc-domain:example.test", start="2026-01-01", end="2026-01-04")
FILES = [(Path("docs/seo-workspace") / ("w2-" + name + ".csv")).read_bytes()
         for name in ("chart", "pages", "page-queries")]


def test_daily_coverage_and_mapping():
    data = snapshot(*FIELDS.values(), FILES)
    assert window(data)["change"] == -30
    assert window(data, "2026-01-04", "2026-01-04")["change"] == 6
    assert window(data, "2026-01-01", "2026-01-02") is None
    data["daily"][0]["clicks"] = None
    assert window(data)["change"] is None
    data["pages"].pop(0)
    view = report(data, {}, "2026-01-03", "2026-01-04", "", "", False)
    assert {r["name"].split("/")[-1]:r["change"] for r in view["rows"]} == {"cars":None, "bikes":5}
    assert contains(FIELDS["property"], "https://a.example.test/cars")
    assert not contains(FIELDS["property"], "https://notexample.test/cars")
    assert not aligned(data["source"], {"landing_origin":"https://unrelated.test"})
    assert not aligned({"property":"https://example.test/dir/"}, {"landing_origin":"http://example.test"})
    assert aligned({"property":"https://example.test/dir/"}, {"landing_origin":"https://example.test"})
    data["source"]["partial"] = True
    assert all(r["change"] is None for r in report(data, {}, "2026-01-03", "2026-01-04", "", "", False)["rows"])
    with pytest.raises(ValueError):
        snapshot(*FIELDS.values(), [FILES[2] + FILES[2].splitlines()[-1]])
    with pytest.raises(ValueError):
        snapshot(*FIELDS.values(), [FILES[2].replace(b",Query", b",Unknown")])


def test_legacy_snapshot_without_digest():
    from fastapi import HTTPException
    from seo_analysis.ui.dashboard import parse_snapshot

    run={"manifest":{"parameters":{"property":"site"}}}
    assert parse_snapshot(b'{"source":{"property":"site"},"daily":[]}',run)["daily"]==[]
    for raw in (b"{",b"null",b'{"source":{"property":"other"}}',
                b'{"source":{"property":"site"},"rows":[1]}'):
        with pytest.raises(HTTPException) as error:
            parse_snapshot(raw,run)
        assert error.value.status_code==409


def test_agency_handoff_after_restart_and_archive(tmp_path):
    ws=studio_workspace(tmp_path)
    def session():
        return TestClient(create_studio(ws),base_url=ORIGIN,headers={"Origin":ORIGIN})

    def page(response):
        assert response.status_code==200,response.text[:300]
        return BeautifulSoup(response.content,"html.parser").main

    def token(response):
        return page(response).select_one("[name=token]")["value"]

    with session() as client:
        for project in ("Other","Agency"):
            create=client.post("/seo/projects",data=dict(name=project,website="https://example.test",
                                                        token=token(client.get("/seo/projects"))))
            assert create.url.path=="/seo/dashboard"
        result=client.post("/seo/dashboard/import",data=dict(FIELDS,project="Agency",token=token(create)),
                           files=[("file",(f"{i}.csv",f)) for i,f in enumerate(FILES)])
        source=result.url.params["source"]
        detail=page(client.get(page(result).select_one(".recovery a.metric-point")["href"]))
        url=detail.select_one('a[href*="investigate="]')["href"]
        form=page(client.get(url)).select_one("form[action='/seo/insights/action']")
        assert client.get(url.split("#")[0]+"&handoff=1").status_code==404
        fields={i["name"]:i["value"] for i in form.select("input")}
        result=client.post(form["action"],data=dict(fields,action="=Check headings"))
        export=page(result).find("a",string="Export saved action and clicks")["href"]
        original=client.get(export).content
        row,=csv.DictReader(StringIO(original.decode("utf-8-sig")))
        assert row["Action"]=="'=Check headings" and row["Snapshot"]==source
        assert row["Project"]=="Agency" and row["Page"]=="https://example.test/cars"
        assert row["Query"]==FILES[2].decode().splitlines()[1].split(",")[2]
        assert (row["Clicks"],row["Click change"],row["Impressions"])==("16","-24","335")
        assert client.get(export.replace("project=Agency","project=Other")).status_code==404

    with session() as reopened:
        path="/seo/organic-traffic-insights?project=Agency&source="+source
        saved=page(reopened.get(path)).select_one("#saved-actions a")
        detail=page(reopened.get(saved["href"]))
        assert reopened.get(detail.find("a",string="Export saved action and clicks")["href"]).content==original
        history=History(ws)
        path=ws.runs_dir/source/"performance.json"
        raw=path.read_bytes()
        dashboard="/seo/dashboard?project=Agency&source="+source
        assert reopened.get(dashboard).status_code==200
        for broken in (b"{",raw.replace(b"example.test",b"another.test"),raw+b" "):
            path.write_bytes(broken)
            for request in (dashboard,export):
                response=reopened.get(request)
                assert response.status_code==409 and "Restore the original" in response.text
        path.unlink()
        for request in (dashboard,export):
            assert reopened.get(request).status_code==404
        path.write_bytes(raw)
        assert reopened.get(dashboard).status_code==200
        assert reopened.get(export).content==original
        history.set_google_connection("Agency","gsc","sc-domain:other.test","Other property")
        assert reopened.get(export).content==original
        assert "Different from connected property" in page(reopened.get(saved["href"])).text
        history.set_archived(source,True)
        assert reopened.get(export).status_code==404
        history.set_archived(source,False)
        assert reopened.get(export).content==original


def test_decline_to_list_and_property_change(tmp_path):
    ws = studio_workspace(tmp_path)
    history = History(ws)
    history.add_project("Zulu", website="https://example.test/")
    history.add_project("Alpha")
    with TestClient(create_studio(ws), base_url=ORIGIN, headers={"Origin": ORIGIN}) as client:
        def doc(path):
            result = client.get(path)
            assert result.status_code == 200, result.text[:300]
            return BeautifulSoup(result.content,"html.parser").main

        root = "/seo/dashboard?project=Zulu"
        token = doc(root).select_one("[name=token]")["value"]
        response = client.post("/seo/dashboard/import", data=dict(FIELDS, token=token, project="Zulu"),
                             files=[("file",(str(i)+".csv", f)) for i,f in enumerate(FILES)])
        assert response.status_code == 200
        source = response.url.params["source"]
        board = doc("/seo/projects?order=change")
        assert "Zulu" in board.select_one("[data-id]").text
        assert "-30" in board.select_one("[data-id]").text
        board_url = str(response.url)+"&q=example&metric=impressions&direction=asc&col=clicks&col=position"
        comparison = doc(board_url).select_one(".recovery")
        detail = doc(comparison.select_one("a.metric-point")["href"])
        returned = detail.select_one('main .page-head a[href^="/seo/dashboard?"]')["href"]
        from urllib.parse import parse_qs, urlsplit
        args = parse_qs(urlsplit(returned).query)
        assert args["metric"]==["impressions"] and args["direction"]==["asc"]
        assert args["q"]==["example"] and args["col"]==["clicks","position"]
        assert args["start"]==[FIELDS["start"]] and args["end"]==[FIELDS["end"]]
        assert doc(returned).select_one('[data-metric="impressions"][aria-current]')
        assert "-30 clicks" in comparison.text and "-35 clicks" in comparison.text
        assert "Matches project website" in comparison.text
        page_link = comparison.select_one("a.metric-point")["href"]
        query = doc(page_link)
        assert "19" in query.text and "70" in query.text
        assert query.select_one("tbody td:nth-child(3)").text == "-24"
        investigate = query.select_one('a[href*="investigate="]')["href"]
        detail = doc(investigate).select_one("#investigation")
        assert "No matching verified sample" in detail.text and "No matching page" in detail.text
        fields = {i["name"]:i["value"] for i in detail.select("form input")}
        fields["board_col"] = [i["value"] for i in detail.select('[name=board_col]')]
        fields["action"] = "Review page headings"
        action_url = "/seo/insights/action"
        assert client.post(action_url,data=fields|{"project":"Alpha"}).status_code==404
        assert client.post(action_url,data=fields|{"landing_page":"https://example.test/fake"}).status_code==404
        assert client.post(action_url,data=fields|{"investigate":"other query"}).status_code==404
        assert not history.tasks("Zulu") and not history.tasks("Alpha")
        result = client.post(action_url,data=fields)
        assert result.status_code==200 and "Saved action" in result.text
        assert result.url.params.get_list("board_col")==["clicks","position"]
        assert client.post(action_url,data=fields|{"action":"Recheck headings"}).status_code==200
        task,=history.tasks("Zulu")
        assert task["action"]=="Recheck headings" and task["baseline_run"]==source
        assert "-24" in task["note"] and task["page_key"]==fields["landing_page"]
        assert doc(investigate).select_one("#investigation textarea").text=="Recheck headings"
        from seo_analysis.research.observation_bundle import Capture, ObservationBundle, payload_digest
        from seo_analysis.ui.seo_reports import save_bundle
        samples = [Capture(id=key,query=fields["investigate"],engine="Google",language="fa",device="mobile",
                           requested_market="IR",effective_market=market,status="complete",depth=10,
                           observed_at=f"2026-01-{day}T08:00:00Z",
                           results=[dict(id="r",kind="organic",rank=4,url=fields["landing_page"])])
                   for key,day,market in [("same","04","IR"),("future","05","IR"),("fallback","03","US")]]
        bundle=ObservationBundle(schema_version=1,kind="serp",target="example.test",collector="Fixture",
                              collector_version="1",source_run_id="example",captures=samples,
                              captures_sha256=payload_digest(samples))
        save_bundle(history,"Zulu",bundle)
        case = doc(investigate).select_one("#investigation")
        assert "Position 4" in case.text
        observations=case.select('a[href*="capture="]')
        assert len(observations)==1 and "capture=same" in observations[0]["href"]
        exported = client.get(query.select_one('a[href*="export=1"]')["href"])
        records = list(csv.DictReader(StringIO(exported.content.decode("utf-8-sig"))))
        assert records[0]["name"] == "خرید خودرو" and records[0]["change"] == "-24"
        assert records[1]["change"] == "" and "sessions" not in records[0]
        assert records[0]["GSC property"] == FIELDS["property"]
        back = doc(query.select_one("#return-page")["href"])
        assert back.select_one("tbody td:nth-child(3)").text == "-35"
        form = query.select_one("form[action='/seo/insights/save']")
        fields = {i["name"]:i["value"] for i in form.select("input[type=hidden]")}
        fields.update(new_list="Recovery", market="IR")
        assert client.post(form["action"], data=dict(fields,terms="دوچرخه")).status_code == 400
        assert client.post(form["action"], data=dict(fields,terms="خرید خودرو")).status_code == 200
        assert KeywordStore(history).members("Zulu","Recovery")[0]["term"] == "خرید خودرو"
        assert client.get(page_link.replace("Zulu","Alpha")).status_code == 404
        other = save(history, "Zulu", FIELDS | {"property":"sc-domain:second.test"}, [FILES[0]])
        history.set_google_connection("Zulu", "gsc", "sc-domain:second.test", "Other")
        assert client.get(root).url.params["source"] == other
        assert "Different from connected property" in doc(root+"&source="+source).text
        history.set_google_connection("Zulu", "gsc", FIELDS["property"], "Main")
        assert client.get(root).url.params["source"] == source
        assert "second.test" not in doc("/seo/projects?order=latest").text


def test_dashboard_ranking_scope(tmp_path):
    from seo_analysis.ui.seo_reports import save_bundle
    from seo_analysis.research.observation_bundle import ObservationBundle
    ws = studio_workspace(tmp_path)
    history = History(ws)
    history.add_project("Rank")
    bundle = ObservationBundle.model_validate_json(Path("docs/seo-workspace/example-competition.json").read_bytes())
    save_bundle(history, "Rank", bundle)
    with TestClient(create_studio(ws), base_url=ORIGIN) as client:
        path = "/seo/dashboard?project=Rank"
        doc = BeautifulSoup(client.get(path).content,"html.parser")
        options = doc.select("select[name=ranking_scope] option")
        assert len(options) >= 2
        for opt in options:
            response = BeautifulSoup(client.get(path+"&ranking_scope="+opt["value"]).content, "html.parser")
            assert response.select_one("select[name=ranking_scope] option[selected]").text == opt.text
            assert opt["value"] in response.select_one(".dash-metrics a[href*='organic-rankings']")["href"]
        assert "Unavailable source" in client.get(path+"&ranking_scope=invalid").text


def test_follow_up_only_pairs_complete_non_overlapping_dates(tmp_path):
    from urllib.parse import urlencode
    from seo_analysis.ui.investigation import saved_reviews
    ws = studio_workspace(tmp_path)
    history=History(ws)
    history.add_project("Follow")
    history.add_project("Separate")
    def add(project,days,prop=FIELDS["property"]):
        rows="Date,Page,Query,Clicks,Impressions\n"+"".join(
            f"2026-01-{day:02},https://example.test/one,topic,{day},45\n" for day in days)
        return save(history,project,dict(property=prop,start="2026-01-01",end="2026-01-06"),[rows.encode()])
    baseline=add("Follow",[1,2])
    path="/seo/organic-traffic-insights?"+urlencode(dict(project="Follow",source=baseline,
         start="2026-01-01",end="2026-01-02",landing_page="https://example.test/one",investigate="topic"))
    with TestClient(create_studio(ws),base_url=ORIGIN,headers={"Origin":ORIGIN}) as c:
        panel=BeautifulSoup(c.get(path).content,"html.parser").select_one("#investigation")
        fields={i["name"]:i["value"] for i in panel.select("form input")}
        assert c.post("/seo/insights/action",data=fields|{"action":"Check copy"}).status_code==200
        other=add("Separate",[5,6])
        complete=add("Follow",[5,6])
        missing=add("Follow",[5])
        wrong=add("Follow",[5,6],"sc-domain:other.test")
        assert c.get(path+"&compare_source="+other).status_code==404
        def compare(key):
            return BeautifulSoup(c.get(path+"&compare_source="+key).content,"html.parser").select_one("#search-check").text
        assert "+8 clicks" in compare(complete)
        for key in (complete,missing,wrong):
            page=BeautifulSoup(c.get(path+"&compare_source="+key).content,"html.parser")
            export=page.find("a",string="Export saved action and clicks")["href"]
            row,=csv.DictReader(StringIO(c.get(export).content.decode("utf-8-sig")))
            assert row["Later snapshot"]==key
            if key==complete:
                assert row["Later change"]=="8" and row["Later clicks"]=="11"
                assert not row["Comparison unavailable"]
            else:
                assert row["Later change"]==row["Later clicks"]==""
                assert row["Comparison unavailable"]
        assert "every day" in compare(missing)
        assert "does not match" in compare(wrong)
        task,=history.tasks("Follow")
        legacy=task|{"review_context":""}
        assert next(saved_reviews([legacy],{baseline}))["link"]
        assert not next(saved_reviews([legacy|{"title":"fake"}],{baseline}))["link"]
    with TestClient(create_studio(ws),base_url=ORIGIN) as reopened:
        current=BeautifulSoup(reopened.get("/seo/organic-traffic-insights?project=Follow&source="+complete).content,"html.parser")
        link=current.select_one("#saved-actions a")["href"]
        assert baseline in link and "Check copy" in reopened.get(link).text
        assert "Check copy" not in reopened.get("/seo/organic-traffic-insights?project=Separate").text
