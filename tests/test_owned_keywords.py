from datetime import date, timedelta
import json

from bs4 import BeautifulSoup
from fastapi.testclient import TestClient
import pytest

from seo_analysis.research.owned_keywords import build_catalog
from seo_analysis.storage.history import History
from seo_analysis.storage.keyword_store import KeywordStore
from seo_analysis.ui.dashboard import TOOL, FILE
from seo_analysis.ui.seo_reports import publish
from seo_analysis.ui.studio import create_studio, studio_workspace


def sample():
    days = [(date(2026,1,1)+timedelta(days=n)).isoformat() for n in range(14)]
    data = dict(source=dict(property="https://example.test/",search_type="web",
                            period_start=days[0],observed=days[-1]),
                daily=[dict(date=d) for d in days],queries=[])
    for n,d in enumerate(days):
        data["queries"].append(dict(date=d,query="کتاب فارسی",clicks=5 if n<7 else 2,
                                    impressions=10 if n!=13 else 40,rank=2 if n!=13 else 7))
    for term in ("كتاب فارسی","چگونه کتاب بخریم؟","English control"):
        data["queries"].append(dict(date=days[-1],query=term,clicks=0,impressions=5,rank=9))
    return data


def test_exact_spelling_missing_days_and_catalog_overlap():
    data = sample()
    raw = dict(source=dict(provider="test",locale="fa-IR",mapping={"intent":"Intent"}),
               rows=[dict(query="کتاب فارسی",volume=0,intent="Informational",row=2),
                     dict(query="English control",volume=30,row=3),
                     dict(query="English control",volume=40,row=4),
                     dict(query="کتاب محلی",volume=44,row=5)])
    combined = build_catalog(data,"snapshot",7,raw,"catalog")
    rows = {r["query"]:r for r in combined["rows"]}
    book = rows["کتاب فارسی"]
    assert book["site_clicks"]==14 and book["site_change"]==-21
    assert book["site_ctr"]==14 and book["site_position"]==4
    assert book["variants"]==2 and book["volume"]==0 and book["origin"]=="Both"
    assert rows["كتاب فارسی"]["volume"] is None and rows["كتاب فارسی"]["site_change"] is None
    assert rows["English control"]["volume"] is None and rows["English control"]["origin"]=="Both · ambiguous"
    assert rows["کتاب محلی"]["site_clicks"] is None
    for invalid in [dict(queries=[]),dict(queries=data["queries"]*2),dict(daily=[]),
                    dict(source=data["source"] | dict(partial=True))]:
        with pytest.raises(ValueError):
            build_catalog(data | invalid,"id",7)


def test_project_to_owned_keywords_and_list(tmp_path):
    ws = studio_workspace(tmp_path)
    history = History(ws)
    data = sample()
    for name in ("Site","Other"):
        history.add_project(name,website=data["source"]["property"],search_defaults=("IR","fa"))
    rid = publish(history,"Site","synthetic",TOOL,FILE,data,data["source"],{"queries":17})
    base = "http://127.0.0.1:8766"
    path = "/seo/keyword-magic-tool?project=Site"
    action = "/seo/discovery/owned"
    def dom(r):
        assert r.status_code==200,r.text[:130]
        return BeautifulSoup(r.content,"html.parser")
    with TestClient(create_studio(ws),base_url=base,headers={"Origin":base}) as c:
        home = dom(c.get(path))
        fields = dict(project="Site",source=rid,span="7",seed="کتاب",
                      token=home.select_one(".owned-source [name=token]")["value"])
        assert c.post(action,data=fields | dict(project="Other")).status_code==404
        assert c.post(action,data=fields | dict(span="56")).status_code==400
        res=c.post(action,data=fields)
        page=dom(res)
        assert c.post(action,data=fields).url==res.url
        assert len(page.select("form[data-basket] tbody tr"))==3
        assert "English control" not in page.select_one("form[data-basket]").text
        limited=dom(c.get(page.find("a",string="Declining")["href"]))
        row,=limited.select("form[data-basket] tbody tr")
        assert "کتاب فارسی" in row.text and "-21" in row.text
        chosen=res.url.params["catalog"]
        saved=c.post("/seo/keywords/save-catalog",data=dict(project="Site",catalog=chosen,
                     row=row.select_one("input[name=row]")["value"],new_list="Books",list_market="IR",token=fields["token"]))
        assert "کتاب فارسی" in dom(saved).text
        assert KeywordStore(history).members("Site","Books")[0]["source_run"]==chosen
        assert c.get(str(res.url).replace("project=Site","project=Other")).status_code==404
        assert "GSC clicks" in c.get(str(res.url)+"&export=csv").text
        from seo_analysis.storage.editorial import load_plan
        from seo_analysis.ui.seo_reports import save_bundle
        from seo_analysis.research.observation_bundle import payload_digest
        from test_keyword_workspace import make_bundle

        phrase = "کتاب فارسی"
        plan_url = dom(saved).find("a",string="Plan entire list")["href"]
        plan_form = dom(c.get(plan_url)).find("button",string="Create plan from list").parent
        plan = c.post("/seo/content/action",data={i["name"]:i["value"] for i in plan_form.select("input")})
        assert "Copied from Books" in dom(plan).text
        pid = plan.url.params["plan"]
        key, = load_plan(history,"Site",pid)["pages"]
        brief = dom(c.get("/seo/seo-content-template",params=dict(project="Site",plan=pid,key=key)))
        assert brief.select_one("[name=terms]").text==phrase
        base_data = dict(project="Site",token=fields["token"])
        setup = dict(base_data,name="Iran",host="example.ir",engine="Google",market="IR",language="fa",
                     device="mobile",collector="Fixture",start="2026-01-01")
        assert c.post("/seo/keywords/create-campaign",data=setup).is_success
        assert c.post("/seo/keywords/track",data=dict(base_data,list="Books",campaign="Iran",term=phrase)).is_success
        sample_bundle = make_bundle()
        captures = [item.model_copy(update={"query":phrase}) for item in sample_bundle.captures]
        save_bundle(history,"Site",sample_bundle.model_copy(update=dict(captures=captures,
                    captures_sha256=payload_digest(captures))))
        tracking = "/seo/position-tracking?project=Site&campaign=Iran&through=2026-12-03"
        history.set_google_connection("Site","gsc","https://other.test/","Other")
        assert c.post(action,data=fields).status_code==409
    with TestClient(create_studio(ws),base_url=base) as c:
        cells=dom(c.get(tracking)).select('table[aria-label="Daily organic rankings"] td[data-state]')
        assert cells[-1].a.text.strip()=="1" and "mobile" in cells[-1].a["href"]
        assert not cells[-2].a
        assert phrase in dom(c.get(str(plan.url))).text
    assert json.loads((ws.runs_dir/chosen/"dataset.json").read_text("utf8"))["source"]["gsc"]==rid


def test_existing_pages_review(tmp_path):
    from seo_analysis.research.owned_keywords import page_choices
    from seo_analysis.storage.editorial import load_plan

    ws = studio_workspace(tmp_path)
    history = History(ws)
    data = sample()
    a,b,c,d = "کتاب فارسی","كتاب فارسی","English control","unseen"
    terms = [a,b,c,d]
    url = "https://example.test/books"
    data["pairs"] = [dict(date="2026-01-14",query=q,url=u,impressions=n,clicks=0)
                     for q,u,n in [(a,url,8),(a,url+"/old",9),(b,url,4),(c,url,1),(c,url+"/en",1)]]
    data["pairs"].append(dict(date="2026-01-13",query=a,url=url,impressions=3,clicks=1))
    pages = page_choices(data,terms)["pages"]
    assert pages[a][0]==dict(url=url,impressions=11,clicks=1)
    assert pages[b][0]["impressions"]==4 and not pages[d]
    for invalid in [dict(pairs=data["pairs"]*2),dict(source=data["source"] | dict(capped=True)),
                    dict(pairs=[data["pairs"][0] | dict(url="bad")])]:
        with pytest.raises(ValueError):
            page_choices(data | invalid,terms)
    for project in ("Site","Other"):
        history.add_project(project,website="https://example.test/")
        KeywordStore(history).create_list(project,"Books","IR",[(q,"") for q in terms])
    rid = publish(history,"Site","synthetic",TOOL,FILE,data,data["source"],{})
    origin = "http://127.0.0.1:8766"
    path = "/seo/keyword-strategy-builder?project=Site&source_list=Books&gsc="+rid
    action = "/seo/content/action"
    with TestClient(create_studio(ws),base_url=origin,headers={"Origin":origin}) as client:
        assert client.get(path.replace("Site","Other")).status_code==404
        preview = BeautifulSoup(client.get(path).content,"html.parser")
        assert "tied leaders" in preview.text and "No exact page evidence" in preview.text
        chosen = {s["aria-label"][11:]:s for s in preview.select('select[form="make-plan"]')}
        assert not chosen[c].select("option[selected]")
        form = {i["name"]:i["value"] for i in preview.select("#make-plan input")}
        assert client.post(action,data=form | dict(gsc="")).status_code==409
        assert client.post(action,data=form | {chosen[a]["name"]:"99"}).status_code==400
        for q in (a,b):
            form[chosen[q]["name"]] = chosen[q].select_one("option[selected]")["value"]
        form[chosen[c]["name"]] = "1"
        result = client.post(action,data=form)
        assert result.status_code==200
        pid = result.url.params["plan"]
        history.set_google_connection("Site","gsc","https://other.test/","Other")
        assert client.post(action,data=form).status_code==409
    saved = load_plan(History(ws),"Site",pid)
    assert {p["target"]:set(p["terms"]) for p in saved["pages"].values()}=={url:{a,b},url+"/en":{c},"":{d}}
