import csv
from io import StringIO
from urllib.parse import parse_qs, urlsplit

from bs4 import BeautifulSoup
from fastapi.testclient import TestClient

from seo_analysis.ui.dashboard import portfolio, build_view
from seo_analysis.ui.studio import create_studio, studio_workspace
from seo_analysis.storage.history import History


def test_pinned_dashboard(tmp_path):
    ws = studio_workspace(tmp_path)
    history = History(ws)
    history.add_project("A", website="https://site.test")
    history.add_project("B")
    first = portfolio(history)
    assert first["A"]["targets"] == portfolio(History(ws))["A"]["targets"]
    origin = "http://127.0.0.1:8766"
    with TestClient(create_studio(ws), base_url=origin) as c:
        def dom(response):
            assert response.status_code == 200, response.text
            return BeautifulSoup(response.content, "html.parser")

        assert c.get("/").url.path == "/seo/projects"
        path = "/seo/dashboard"
        token = dom(c.get(path+"?project=A")).select_one('[name=token]')["value"]
        params = dict(project="A", property="sc-domain:site.test", start="2026-01-01", end="2026-01-03", token=token)
        daily = "Date,Clicks,Impressions,Position\n2026-01-01,10,99,2\n2026-01-03,0,1,40\n"
        pages = "Top pages,Clicks,Impressions,Position\n"+"".join(
            f"https://site.test/{i:02},{i},100,2\n" for i in range(30))

        def upload(data, text=daily):
            return c.post(path+"/import", data=data, headers={"Origin": origin}, follow_redirects=False,
                          files=[("file", ("chart.csv", text)), ("file", ("pages.csv", pages))])

        saved = upload(params)
        assert saved.status_code == 303, saved.text
        url = saved.headers["location"]
        assert upload(params).headers["location"] == url
        assert len(history.list_runs("A")) == 1
        assert upload(params, daily+"2026-01-01,1,5,2\n").status_code == 400
        assert upload(params | {"token":"bad"}).status_code == 403
        assert upload(params | {"property":"https://site.test/blog/"}).headers["location"] != url
        doc = dom(c.get(url))
        assert dom(c.get(doc.select_one("[data-metric]")["href"])).select_one("#pages")
        assert "2.38" in doc.text and "1 missing day" in doc.text
        assert len(doc.select(".gap")) == 1
        assert len(doc.select("#pages tbody tr")) == 25
        assert "sc-domain:site.test" in doc.select_one("[name=source] [selected]").text
        assert c.get(url.replace("project=A","project=B")).status_code == 404
        picked = doc.select_one("[name=pick]")["value"]
        later = dom(c.get(url+"&pick="+picked+"&page=2"))
        assert len(later.select("#pages tbody tr")) == 5
        assert later.select_one("[name=pick]")["value"] == picked
        exported = c.get(url+"&pick="+picked+"&export=csv&col=clicks&subset=selected")
        rows = list(csv.reader(StringIO(exported.content.decode("utf-8-sig"))))
        assert len(rows) == 2 and rows[1][:3] == ["https://site.test/29","29","sc-domain:site.test"]
        assert rows[1][-1] == parse_qs(urlsplit(url).query)["source"][0]
        assert c.get(url+"&export=xlsx").content.startswith(b"PK")
        assert "restore the full dates" in dom(c.get(url+"&start=2026-01-02")).text.lower()
        assert len(dom(c.get(url+"&q=/02")).select("#pages tbody tr")) == 1


def test_daily_fixture_and_missing_values(tmp_path):
    from pathlib import Path
    from seo_analysis.research.performance import metrics
    from seo_analysis.ui.dashboard import save

    assert metrics([{"clicks": None, "impressions": 100}])["clicks"] is None
    assert metrics([{"clicks": 0, "impressions": 0}])["ctr"] is None
    assert metrics([{"impressions": 99, "rank": 2}, {"impressions": 1, "rank": 40}])["position"] == 2.38
    ws = studio_workspace(tmp_path)
    history = History(ws)
    history.add_project("Sample")
    folder = Path(__file__).parents[1] / "docs/seo-workspace"
    files = [(folder / f"example-{key}.csv").read_bytes() for key in ("chart", "pages")]
    source = save(history, "Sample", dict(property="example.test", start="2026-01-01", end="2026-01-28"), files)
    with TestClient(create_studio(ws), base_url="http://127.0.0.1:8766") as c:
        res = c.get("/seo/dashboard?project=Sample")
        assert res.url.params["source"] == source
        assert "207" in res.text and "1 missing day" in res.text
        assert "207" in c.get("/seo/projects").text
        assert "Compared with" in c.get(str(res.url)+"&start=2026-01-22").text
        history.set_archived(source, True)
        assert c.get(res.url).status_code == 404


def test_dashboard_from_projects_with_zero_one_and_multiple_projects(tmp_path):
    ws = studio_workspace(tmp_path)
    history = History(ws)
    origin = "http://127.0.0.1:8766"
    with TestClient(create_studio(ws), base_url=origin, headers={"Origin": origin}) as client:
        def open_dashboard(path="/seo/projects"):
            projects = BeautifulSoup(client.get(path).text, "html.parser")
            link = projects.select_one('aside a[href^="/seo/dashboard"]')
            response = client.get(link["href"])
            assert response.status_code == 200 and response.url.path == "/seo/dashboard"
            doc = BeautifulSoup(response.text, "html.parser")
            assert doc.select_one("aside [aria-current]").text == "Dashboard"
            assert "SEO Dashboard" in doc.h1.text
            return response, doc

        _, empty = open_dashboard()
        assert len(empty.select(".dash-metrics a"))==4
        assert "Site Health" in empty.main.text and "Top keywords" in empty.main.text
        assert not BeautifulSoup(client.get("/seo/projects").text,"html.parser").select(".dash-grid")
        create = empty.select_one('#create-project form')
        created = client.post(create["action"], data={"name": "First", "token": create.select_one("[name=token]")["value"]})
        assert created.url.path == "/seo/dashboard" and created.url.params["project"] == "First"
        assert open_dashboard()[0].url.params["project"] == "First"
        history.add_project("Second")
        portfolio = BeautifulSoup(client.get("/seo/projects").text, "html.parser")
        panel = portfolio.select_one('[data-chart="Compare projects"]')
        assert len(panel.select('[data-measure="Clicks (GSC)"] .missing'))==2
        assert [x.text for x in panel.select('[data-measure="Campaigns"] b')]==["0","0"]
        assert all("position-tracking" in x["href"] for x in panel.select('[data-measure="Campaigns"] a'))
        response, doc = open_dashboard()
        assert response.url.params["project"] == doc.select_one("#project [selected]").text
        assert doc.select_one('a[href$="#create-project"]')
        assert open_dashboard("/seo/projects?project=Second")[0].url.params["project"] == "Second"
        assert client.get("/seo/dashboard?source=ambiguous").status_code == 404
        assert client.get("/seo/dashboard?project=unknown").status_code == 404


def test_snapshot_period_controls():
    from starlette.datastructures import QueryParams
    payload=dict(source=dict(period_start="2026-02-01",observed="2026-02-20"),
                 daily=[dict(date="2026-02-20",clicks=0,impressions=10,position=1)])
    args=QueryParams("q=car&metric=impressions&ranking_scope=IR&col=position&col=clicks")
    view=build_view("A","snapshot",payload,args)
    assert [r[0] for r in view["ranges"]]==["Last 7 days","Full period"]
    recent=QueryParams(urlsplit(view["ranges"][0][1]).query)
    assert recent["start"]=="2026-02-14" and recent.getlist("col")==["position","clicks"]
    week=build_view("A","snapshot",payload,recent)
    assert week["missing"]==6 and not week["steps"][1][1]
    prior=QueryParams(urlsplit(week["steps"][0][1]).query)
    assert prior["start"]=="2026-02-07" and prior["end"]=="2026-02-13"
    assert prior["q"]=="car" and prior["ranking_scope"]=="IR" and "pick" not in prior
    earlier=build_view("A","snapshot",payload,prior)
    assert not earlier["steps"][0][1] and earlier["steps"][1][1]==view["ranges"][0][1]


def test_project_search_setup(tmp_path):
    ws=studio_workspace(tmp_path)
    history=History(ws)
    origin="http://127.0.0.1:8766"
    with TestClient(create_studio(ws),base_url=origin,headers={"Origin":origin}) as c:
        token=BeautifulSoup(c.get("/seo/projects").text,"html.parser").select_one("[name=token]")["value"]
        args=dict(token=token,name="New",website="example.test",market="ir",language="FA",device="mobile")
        assert c.post("/seo/projects",data=dict(args,market="wrong")).status_code==400
        assert not history.projects()
        result=c.post("/seo/projects",data=args)
        assert result.status_code==200
        assert history.targets("New")[0]["url"]=="https://example.test"
        assert history.search_defaults("New")==dict(project="New",market="IR",language="fa")
        with history.transaction() as db:
            db.execute("UPDATE studio_search_defaults SET device='mobile' WHERE project='New'")
        assert "device" not in History(ws).search_defaults("New")
        links=BeautifulSoup(c.get("/seo/projects").text,"html.parser")
        connect=links.find("a",string="Connect GSC")["href"]
        setup=BeautifulSoup(c.get(connect).text,"html.parser")
        assert setup.select_one("#gsc-setup details[open] [name=client_file]")
        assert setup.select_one("#gsc-import input[type=file]")
        assert c.post("/seo/projects/defaults",data=dict(args,project="New",device="desktop")).status_code==200
        assert c.post("/seo/projects/defaults",data=dict(args,project="New",market="XX")).status_code==400
        assert c.post("/seo/projects/defaults",data=dict(args,project="New",language="zz")).status_code==400
        assert History(ws).search_defaults("New")==dict(project="New",market="IR",language="fa")
        assert not setup.select(".market-settings [name=device]")
        assert len(setup.select(".market-settings select[name=market] option"))==249
        assert len(setup.select(".market-settings select[name=language] option"))==184
        assert c.post("/seo/projects/defaults",data=dict(args,project="Missing")).status_code==404


def test_practice_is_separate(tmp_path):
    from pathlib import Path
    from seo_analysis.ui.studio import practice_app

    origin="http://127.0.0.1:8767"
    for name in ("first","reset"):
        app=practice_app(tmp_path/name,Path("docs/seo-workspace"),8767)
        with TestClient(app,base_url=origin,headers={"Origin":origin}) as c:
            page=BeautifulSoup(c.get("/").text,"html.parser")
            assert "Practice workspace" in page.text
            assert page.select_one("[data-gsc-trend=clicks] strong").text=="170"
            assert "-30 clicks" in page.select_one(".recovery").text
            assert c.post("/tools/search-traffic/connect/gsc").status_code==400
            assert not History(studio_workspace(tmp_path/"regular")).projects()


def test_dashboard_daily_rates_missing_days_and_rank_direction():
    from starlette.datastructures import QueryParams
    from seo_analysis.ui.dashboard import build_view
    data = {"source":{"period_start":"2026-02-01","observed":"2026-02-05"},
            "daily":[dict(date=f"2026-02-0{d}",clicks=clicks,impressions=views,rank=rank)
                     for d,clicks,views,rank in [(1,5,50,5),(2,2,20,3),(4,1,10,1),(5,0,0,None)]]}
    view = build_view("A","sample",data,QueryParams(metric="position"))
    assert view["missing"]==1 and view["previous"] is None
    assert view["metrics"]["ctr"]==10
    assert view["metrics"]["position"]==4
    assert len(view["curves"]["ctr"])==2 and len(view["curves"]["ctr"][1])==1
    assert view["curves"]["position"][0][0][1] > view["curves"]["position"][0][1][1]
    assert view["segments"][-1][0][1] == 5
    assert view["trend"][-1][1] is None
    query = QueryParams(start="2026-02-02",end="2026-02-02")
    assert build_view("A","sample",data,query)["previous"]
    data["source"]["partial"] = True
    assert build_view("A","sample",data,query)["previous"] is None
