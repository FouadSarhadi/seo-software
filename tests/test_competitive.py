import csv
from io import StringIO
from urllib.parse import parse_qs, urlsplit

from bs4 import BeautifulSoup
from fastapi.testclient import TestClient

from seo_analysis.research.competitive import analyze, classify, index, matches, target
from seo_analysis.research.observation_bundle import Capture, ObservationBundle, payload_digest
from seo_analysis.storage.history import History
from seo_analysis.ui.competitive import REPORTS
from seo_analysis.ui.seo_reports import save_bundle
from seo_analysis.ui.studio import create_studio, studio_workspace


def corpus():
    def sample(name, query, hosts, day=2, depth=10, effective="IR", device="mobile"):
        results = [dict(id="r"+str(i),kind="organic",rank=i,url="https://"+host+"/item")
                   for i,host in enumerate(hosts,1)]
        results.append(dict(id="ad",kind="paid",rank=1,url="https://a.test/ad"))
        return Capture(id=name,query=query,engine="Google",language="fa",device=device,
                       requested_market="IR",effective_market=effective,status="complete",depth=depth,
                       observed_at=f"2026-01-0{day}T08:00:00Z",results=results)
    samples = [
        sample("both","red car",["b.test","a.test","a.test"]),
        sample("only","red bike",["shop.a.test"]),
        sample("lost","blue car",["b.test"]),
        sample("ahead","blue bike",["a.test","b.test"]),
        sample("neither","green",["nota.test"]),
        sample("old","red car",["b.test"],1),
        sample("other","different",["a.test"],1),
        sample("short","red car",["a.test"],depth=5),
        sample("fallback","red car",["a.test"],effective="WORLDWIDE"),
        sample("desktop","red car",["a.test"],device="desktop"),
    ]
    return ObservationBundle(schema_version=1,kind="serp",target="a.test",collector="Fixture",
                             collector_version="1",source_run_id="comparison",captures=samples,
                             captures_sha256=payload_digest(samples))


def test_multi_target_and_repeated_checks():
    assert classify([None, 3, None]) == ["Untapped"]
    assert classify([None, 3, 5]) == ["Missing", "Untapped"]
    assert classify([3, 4, 1]) == ["Shared"]
    bundle = corpus()
    latest = bundle.captures[0].model_copy(update={"id":"repeat", "results":[],
        "observed_at":bundle.captures[0].observed_at.replace(hour=9)})
    partial = latest.model_copy(update={"id":"partial", "status":"partial","reason":"Interrupted"})
    groups, excluded = index(bundle.model_copy(update={"captures":[*bundle.captures,latest,partial]}))
    assert groups["google","IR","fa","mobile",10]["2026-01-02"]["red car"].id=="repeat"
    assert excluded["partial"]==excluded["superseded same-day sample"]==1


def test_sets():
    groups, excluded = index(corpus())
    assert len(groups)==3 and sum(excluded.values())==1
    days = groups["google","IR","fa","mobile",10]
    def report(segment="All",mode="domain"):
        return analyze(days,"2026-01-02",["a.test","b.test"],mode,segment=segment)
    data = report()
    assert data["counts"]["a.test"] == {"red car","red bike","blue bike"}
    assert data["comparisons"][0]["shared_with_owned"] == 2
    assert data["timeline"][0] == ("2026-01-01",1,[0,1],[1,1])
    assert data["pages"][0][1] == {"red car":2,"blue bike":1}
    assert len(report(mode="host")["counts"]["a.test"]) == 2
    for label, terms in {"Shared":{"red car","blue bike"},"Unique":{"red bike"},"Missing":{"blue car"},
                         "Weaker":{"red car"},"Stronger":{"blue bike"}}.items():
        assert {r["query"] for r in report(label)["gap_rows"]} == terms
    url = "https://a.test/item"
    assert matches("a.test",url,target("https://a.test/it","prefix"),"prefix")
    assert not matches("a.test",url,target(url+"?a=1","url"),"url")


def test_competitor_journey(tmp_path):
    ws = studio_workspace(tmp_path)
    history = History(ws)
    history.add_project("Site")
    history.add_project("Other")
    rid = save_bundle(history,"Site",corpus())
    with TestClient(create_studio(ws),base_url="http://127.0.0.1:8766") as client:
        def doc(path, **params):
            response = client.get(path,params=params) if params else client.get(path)
            assert response.status_code == 200,response.text[:300]
            return BeautifulSoup(response.text,"html.parser").main

        state = dict(project="Site",dataset=rid,focus_capture="both",target="a.test",rivals="b.test",q="red")
        for slug in REPORTS:
            suffix = " a.test" if slug == "domain-overview" else ""
            assert doc("/seo/"+slug,**state).h1.text == REPORTS[slug] + suffix
        compare="/seo/compare-domains"
        def channel_rows(**params):
            response=client.get(compare,params=state|dict(channel_csv=1,interval="months")|params)
            assert response.status_code==200
            return list(csv.DictReader(StringIO(response.content.decode("utf-8-sig"))))
        own=[r for r in channel_rows() if r["Target"]=="a.test"]
        assert len(own)==4 and {r["Matched query-days"] for r in own}=={"2"}
        assert {r["Eligible query-days"] for r in own}=={"3"} and own[0]["Results"]=="3"
        assert channel_rows(mode="host")[0]["Matched query-days"]=="1"
        paid=channel_rows(channel="paid",from_day="2026-01-02")
        assert len(paid)==4 and paid[0]["Matched query-days"]=="2" and paid[-1]["Matched query-days"]=="0"
        assert {r["URL"] for r in paid}=={"","https://a.test/ad"}
        assert "Import backlink evidence" in doc(compare,**state,channel="backlinks").text
        for invalid in [dict(interval="weeks"),dict(channel="all"),dict(from_day="2026-01-02",to_day="2026-01-01")]:
            assert client.get(compare,params=state|invalid).status_code==400
        domain = doc("/seo/domain-overview",**state)
        pinned = doc("/seo/domain-overview",**state,period="1M",granularity="months",baseline="2026-01-01")
        older = pinned.select_one('a:-soup-contains("Earlier sample")')["href"]
        moved = parse_qs(urlsplit(older).query)
        assert moved["day"]==["2026-01-01"] and "baseline" not in moved
        assert moved["period"]==["1M"] and moved["granularity"]==["months"] and moved["q"]==["red"]
        earlier = doc(older)
        later = earlier.select_one('a:-soup-contains("Later sample")')["href"]
        assert parse_qs(urlsplit(later).query)["scope"]==moved["scope"]
        link = domain.select_one('a[href^="/seo/keyword-gap?"]')["href"]
        args = {k:v[0] for k,v in parse_qs(urlsplit(link).query).items()}
        args["segment"] = "Weaker"
        gap = doc("/seo/keyword-gap",**args)
        assert "red car" in gap.text and "blue car" not in gap.text
        rival = next(a for a in gap.select("tbody a") if a.text=="https://b.test/item")
        detail = doc(rival["href"])
        assert "No matching project crawl evidence" in detail.text
        back = detail.select_one("#back-report")["href"]
        assert parse_qs(urlsplit(back).query) == {k:[v] for k,v in args.items()}
        assert doc(back).text==gap.text
        assert parse_qs(urlsplit(gap.select_one("[data-applied]")["data-applied"]).query)=={k:[v] for k,v in args.items()}
        reset=gap.select_one("[data-view-key] a")["href"]
        assert "blue car" in doc(reset).text
        assert gap.select_one("[data-view-key]")["data-view-key"]==doc(reset).select_one("[data-view-key]")["data-view-key"]
        export = client.get(back+"&download=1").content.decode("utf-8-sig")
        assert [r["Organic rank"] for r in csv.DictReader(StringIO(export))]==["2","3","1"]
        assert "incomplete" in doc("/seo/domain-overview",project="Site",focus_capture="fallback").text
        assert client.get(back.replace("project=Site","project=Other")).status_code==404
