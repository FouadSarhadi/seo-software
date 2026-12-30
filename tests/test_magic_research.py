"""Regression coverage of the regular, local project workflow. No external calls."""

import json

import pytest
from bs4 import BeautifulSoup
from fastapi.testclient import TestClient

from seo_analysis.research import keyword_suggestions as feeds
from seo_analysis.research.keyword_signals import (
    analyze_serp,
    intent_hint,
    related_rows,
    site_gaps,
    suggestions,
)
from seo_analysis.storage.history import History
from seo_analysis.ui.dashboard import TOOL, FILE
from seo_analysis.ui.magic_sources import clean_record
from seo_analysis.ui.seo_reports import publish
from seo_analysis.ui.studio import create_studio, studio_workspace
from test_owned_keywords import sample

BASE = "http://127.0.0.1:8766"
TAB = "/seo/keyword-magic-tool?project=Site"
API = "/seo/discovery/"


def dom(response):
    assert response.status_code == 200, response.text[:180]
    return BeautifulSoup(response.content, "html.parser")


def client(workspace):
    return TestClient(create_studio(workspace), base_url=BASE, headers={"Origin": BASE})


@pytest.fixture
def project(tmp_path):
    ws = studio_workspace(tmp_path)
    history = History(ws)
    data = sample()
    for name in ("Site", "Other"):
        history.add_project(
            name, website=data["source"]["property"], search_defaults=("IR", "fa")
        )
    rid = publish(
        history, "Site", "synthetic", TOOL, FILE, data, data["source"], {"queries": 17}
    )
    with client(ws) as c:
        token = dom(c.get(TAB)).select_one("#km-expand [name=token]")["value"]
        yield ws, c, dict(project="Site", token=token), rid


def upload(c, auth, content, filename="file.csv", locale="fa-IR", provider="Example"):
    fields = auth | dict(
        report="keyword-magic-tool",
        locale=locale,
        provider=provider,
        observed="2026-01-14",
    )
    response = c.post(API + "import", data=fields, files={"file": (filename, content)})
    dom(response)
    return response


def preview(c, url, row=1):
    response = c.get(str(url) + "&peek=" + str(row))
    assert response.status_code == 200, response.text[:150]
    return response.json()


def test_gsc_attaches_to_selected_catalog_without_changing_research(project):
    ws, c, auth, rid = project
    original = upload(
        c,
        auth,
        "Keyword,Volume,KD,CPC (USD)\nکتاب فارسی,0,48%,0.70\nکتاب محلی,6300,21,0\n",
    )
    catalog = original.url.params["catalog"]
    data = auth | dict(source=rid, span="7", attach="1", supplement=catalog)
    joined = c.post(API + "owned", data=data)
    assert len(dom(joined).select("[data-plus]")) == 2
    assert joined.url.params["catalog"] == catalog
    assert joined.url.params["site"] != catalog
    existing = preview(c, joined.url)["row"]
    assert existing["origin"] == "Both" and existing["site_clicks"] == 14
    assert (
        existing["volume"] == 0
        and existing["difficulty"] == 48
        and existing["cpc_usd"] == 0.7
    )
    assert existing["site_ctr"] == 14 and existing["site_position"] == 4
    new = preview(c, joined.url, 2)["row"]
    assert new["site_clicks"] is None and new["volume"] == 6300
    assert (
        len(dom(c.get(str(joined.url) + "&evidence=Both")).select("[data-plus]")) == 1
    )
    assert (
        len(dom(c.get(str(joined.url) + "&evidence=Variants")).select("[data-plus]"))
        == 1
    )
    exported = c.get(str(joined.url) + "&export=csv")
    assert "GSC clicks" in exported.text and "کتاب محلی" in exported.text
    assert "English control" not in exported.text
    assert "site_clicks" not in preview(c, original.url)["row"]
    assert (
        c.get(str(joined.url).replace("project=Site", "project=Other")).status_code
        == 404
    )
    assert c.get(str(original.url) + "&site=" + catalog).status_code == 404
    assert c.post(API + "owned", data=data | {"project": "Other"}).status_code == 404
    assert dom(c.get(TAB)).select_one("#km-search option[selected]")["value"] == catalog
    with client(ws) as reopened:
        assert preview(reopened, joined.url)["row"] == existing


def observed():
    return dict(
        query="کتاب فارسی",
        date="2026-01-14T16:00:00Z",
        answer="A visible reply",
        questions=["کتاب فارسی چیست؟"] + [f"Question {i}?" for i in range(12)],
        related=["کتاب فارسی", "کتاب محلی", "كتاب محلی", "کتاب فارسی چیست"]
        + [f"Term {i}" for i in range(18)],
        organic=[
            dict(title="دانلود كتاب فارسی", url="https://example.test/books"),
            dict(title="Duplicate", url="https://example.test/books"),
            dict(title="منبع", url="https://notexample.test/"),
        ],
        links=["https://www.example.test/books", "https://outside.test/"],
    )


def test_google_observations_are_durable_isolated_and_combined(project):
    ws, c, auth, rid = project
    text = "Keyword,Volume\nکتاب فارسی,100\nکتاب فارسی چیست؟,0\nکتاب محلی,32\nخرید کتاب فارسی,46\n"
    initial = upload(c, auth, text)
    catalog = initial.url.params["catalog"]
    fields = auth | dict(row="1", catalog=catalog, record=json.dumps(observed()))
    url = API + "google-preview"
    first = c.post(url, data=fields)
    assert first.status_code == 200, first.text
    assert first.json() == c.post(url, data=fields).json()
    assert c.post(url, data=fields | dict(row="3")).status_code == 400
    assert c.post(url, data=fields | dict(project="Other")).status_code == 404
    assert c.post(url, data=fields | dict(token="")).status_code in (400, 403)
    second = dict(
        query="کتاب فارسی",
        date="2026-01-15T01:00:00Z",
        questions=["چگونه کتاب فارسی بخریم؟"],
        related=["کتاب محلی", "تازه"],
    )
    assert c.post(url, data=fields | dict(record=json.dumps(second))).status_code == 200
    with client(ws) as reopened:
        data = preview(reopened, initial.url)
        assert data["google"]["date"].startswith("2026-01-15")
        assert data["google"]["answer"] == "" and data["analysis"]["pages"] == 0
        qs = {r["term"]: r for r in data["questions"]}
        rel = {r["term"]: r for r in data["related"]}
        assert len(qs) == 14 and len(rel) == 21
        assert qs["کتاب فارسی چیست؟"]["volume"] == 0
        assert rel["کتاب محلی"]["volume"] == 32 and rel["Term 17"]["volume"] is None
        assert rel["خرید کتاب فارسی"]["source"] == "Catalog"
        assert "کتاب فارسی" not in rel and "كتاب محلی" not in rel
        assert preview(reopened, initial.url, 2)["google"] is None
    other = upload(c, auth, text, locale="fa-AF")
    assert preview(c, other.url)["google"] is None
    same = upload(c, auth, text, provider="Second")
    assert preview(c, same.url)["google"] is not None


def test_signal_quality_and_untrusted_capture():
    record = clean_record(observed(), "کتاب فارسی")
    stats = analyze_serp(
        record["query"], record["organic"], record["links"], "https://example.test"
    )
    assert stats["own_index"] == 1 and stats["title_matches"] == 1
    assert stats["cited"] and stats["also_organic"] == ["example.test"]
    assert stats["pages"] == 2 and stats["domains"] == 2
    assert stats["peers"] == [{"domain": "notexample.test", "pages": 1}]
    for bad in (
        dict(links=["javascript:bad()"]),
        dict(links=["https://user:pass@host.test/"]),
        dict(date="2099-01-01T00:00:00Z"),
        dict(query="other"),
        dict(questions="wrong type"),
    ):
        with pytest.raises(ValueError):
            clean_record(observed() | bad, "کتاب فارسی")
    for term, expected in [
        ("چطور کتاب بخریم", "Informational"),
        ("ورود به سایت", "Navigational"),
        ("درخواست دمو", "Transactional"),
        ("bpms pricing", "Commercial"),
        ("bpms", ""),
    ]:
        assert intent_hint(term)[0] == expected
    rows = [
        dict(term=term, row=i, volume=0)
        for i, term in enumerate(
            [
                "olive oil",
                "motor oil",
                "olive oil recipes",
                "what is olive oil",
                "just of the",
            ]
        )
    ]
    assert {r["term"] for r in related_rows("olive oil", rows)} == {
        "olive oil recipes",
        "what is olive oil",
    }
    assert suggestions("olive oil", rows + [rows[2]])["related"][0]["volume"] is None
    peers = [
        dict(row=i, site_position=2, site_clicks=2, site_impressions=20)
        for i in range(5)
    ]
    target = dict(row=7, site_position=2.8, site_clicks=0, site_impressions=50)
    assert site_gaps(peers + [target])[7] == dict(gap=5, peers=5, ctr=10, upper=3)
    assert not site_gaps(peers[1:] + [target])
    assert not site_gaps(peers + [target | dict(site_position=3.1)])


def test_export_adapters_separate_organic_paid_and_relative_metrics(project):
    ws, c, auth, _ = project

    def data(raw, name="report.csv", row=1):
        result = upload(c, auth, raw, name)
        return preview(c, result.url, row)

    ads = (
        "Keyword Stats 2026-02-01\nDecember 1, 2025 - January 31, 2026\n"
        "Keyword\tCurrency\tAvg. monthly searches\tCompetition (indexed value)\t"
        "Top of page bid (low range)\tSearches: Jan 2026\tSearches: Dec 2025\n"
        "کتاب\tEUR\t8,900\t99\t1.7\t0\t12000\n"
    )
    planner = data(ads.encode("utf-16"))
    assert planner["row"]["volume"] == 8900
    assert planner["row"]["difficulty"] is None and planner["row"]["cpc_usd"] is None
    assert planner["reported_trend"] == [
        {"date": "2025-12", "volume": 12000},
        {"date": "2026-01", "volume": 0},
    ]
    trends = data(
        'Category: All categories\n\nکتاب\nTOP\nالف,100\n\nRISING\nب,"+1,200%"\n', row=2
    )
    assert (
        trends["row"]["trend_signal"] == "RISING +1,200%"
        and trends["row"]["volume"] is None
    )
    persian = data(
        "کلمه کلیدی,حجم جستجو,سختی کلمه کلیدی,قصد جستجو\nسوال,۱٬۲۳۴,۴۸٪,تجاری\n"
    )
    assert persian["row"]["volume"] == 1234 and persian["row"]["difficulty"] == 48
    assert persian["row"]["intent"] == "تجاری"
    competition = data(
        "Keyword,Global volume,CPC,Currency,Keyword Difficulty\nalpha,11000,2.3,EUR,101"
    )
    assert competition["reported_global"] == 11000
    assert (
        competition["row"]["cpc_usd"] is None
        and competition["row"]["difficulty"] is None
    )

    def structured(obj):
        return data(json.dumps(obj), "keywords.json")

    gads = structured(
        dict(
            results=[
                dict(
                    text="سوال",
                    keywordMetrics=dict(
                        avgMonthlySearches="9000",
                        competitionIndex=98,
                        lowTopOfPageBidMicros=800000,
                        monthlySearchVolumes=[
                            dict(year="2025", month="FEBRUARY", monthlySearches="8200")
                        ],
                    ),
                )
            ]
        )
    )
    assert (
        gads["row"]["volume"] == 9000 and gads["reported_trend"][0]["date"] == "2025-02"
    )
    assert gads["row"]["difficulty"] is None and gads["row"]["cpc_usd"] is None
    labs = structured(
        dict(
            tasks=[
                dict(
                    result=[
                        dict(
                            items=[
                                dict(
                                    keyword_data=dict(
                                        keyword="سوال",
                                        keyword_properties=dict(keyword_difficulty=35),
                                        keyword_info=dict(search_volume=510, cpc=99),
                                        search_intent_info=dict(
                                            main_intent="commercial"
                                        ),
                                    )
                                )
                            ]
                        )
                    ]
                )
            ]
        )
    )
    assert labs["row"]["volume"] == 510 and labs["row"]["difficulty"] == 35
    assert labs["row"]["cpc_usd"] is None
    serp = structured(
        dict(related_questions=[dict(question="بدون علامت")], extra="discard this")
    )
    assert serp["row"]["is_question"] and "discard this" not in json.dumps(serp)
    assert structured(dict(results=[dict(query="brave")]))["row"]["term"] == "brave"


def test_feeds_relevance_cache_and_free_account_guard(project, monkeypatch):
    ws, c, auth, rid = project
    seed = "نرم افزار مدیریت فرایند"
    calls = []

    def network(url, params):
        calls.append((url, params))
        if "qwant" in url:
            return {"data": {"items": [{"value": "نرم‌افزار مدیریت فرایندها"}]}}
        if "bing" in url:
            return [
                seed,
                [seed, "نرم افزار مدیریت فرایندها", "دانلود نرم افزار مدیریت دانلود"],
            ]
        if "duckduckgo" in url:
            return ["wrong", ["lost"]]
        if "yahoo" in url:
            raise ValueError("unavailable")
        raise AssertionError("Unexpected outbound request")

    monkeypatch.setattr(feeds, "_get", network)
    feeds._fetch.cache_clear()
    form = auth | dict(
        seed=seed, language="fa", market="IR", provider=list(feeds.DEFAULT)
    )
    result = c.post(API + "suggest", data=form)
    assert result.status_code == 200, result.text
    items = result.json()["items"]
    assert len(items) == 2 and items[0]["sources"] == ["Bing", "Qwant"]
    assert items[0]["checked"] and not items[1]["checked"]
    assert result.json()["unavailable"] == ["DuckDuckGo", "Yahoo"]
    assert all(
        set(params.values()).isdisjoint({"Site", "example.test", auth["token"]})
        for _, params in calls
    )
    c.post(API + "suggest", data=form)
    assert len(calls) == 6  # successes cached, failures retry
    assert (
        c.post(API + "suggest", data=form | {"provider": "foreign"}).status_code == 400
    )
    assert c.post(API + "suggest", data=form | {"project": "Other!"}).status_code == 404
    saved = c.post(
        API + "ideas",
        data=auth
        | dict(items=json.dumps(items[:1]), seed=seed, language="fa", market="IR"),
    )
    assert saved.status_code == 200, saved.text
    row = preview(c, saved.json()["url"])["row"]
    assert row["volume"] is None and row["sources"] == ["Bing", "Qwant"]
    monkeypatch.setenv("SHERLOCK_SERPAPI_KEY", "synthetic")
    for remaining, plan, total in ((0, "free", 0), (2, "paid", 2), (1, "free", 4)):

        def deny(url, params):
            assert url.endswith("/account.json")
            return dict(
                plan_id=plan, plan_searches_left=remaining, total_searches_left=total
            )

        monkeypatch.setattr(feeds, "_get", deny)
        with pytest.raises(ValueError):
            feeds._google(seed, "fa", "IR")

    def allow(url, params):
        if url.endswith("/account.json"):
            return dict(plan_id="free", plan_searches_left=1, total_searches_left=1)
        return dict(
            search_metadata=dict(status="Success"),
            search_parameters=dict(q=seed),
            related_questions=[dict(question="چیست؟")],
            related_searches=[dict(query="نرم افزار")],
        )

    monkeypatch.setattr(feeds, "_get", allow)
    assert feeds._google(seed, "fa", "IR") == [
        ("چیست؟", "Google questions"),
        ("نرم افزار", "Google related searches"),
    ]
    feeds._fetch.cache_clear()


def test_number_enrichment_requires_exact_matches_and_compatible_scope(project):
    ws, c, auth, _ = project
    assert (
        dom(c.get(TAB)).select_one("#km-search option[selected]")["value"] == "discover"
    )
    original = upload(
        c, auth, "Keyword,Volume\nکتاب,0\nروان,\nدرخت,\nجدید,\nنرم‌افزار,\n"
    )
    export = "Keyword,Volume,KD %,CPC (USD),Global volume,Jan 2026,Feb 2026\nکتاب,50,40,0,400,35,65\nروان,55,45,1,600,7,9\nدرخت,88,48,2,,,\nدرخت,33,45,2,,,\nنرم افزار,110,32,5,,,\n"
    ref = upload(c, auth, export, provider="Reference")
    foreign = upload(c, auth, export, locale="fa-AF", provider="Elsewhere")
    enriched = str(original.url) + "&measure=" + ref.url.params["catalog"]
    view = dom(c.get(enriched))
    assert len(view.select("[data-plus]")) == 5
    assert "Filled 2 rows" in view.text and "1 ambiguous" in view.text
    item = preview(c, enriched)
    assert item["row"]["volume"] == 0 and item["row"]["difficulty"] == 40
    assert item["reported_global"] == 400 and item["reported_trend"][1]["volume"] == 65
    assert item["measurements"]["provider"] == "Reference"
    assert "volume" not in item["row"]["filled_fields"]
    assert preview(c, enriched, 2)["row"]["volume"] == 55
    for i in (3, 4, 5):
        assert preview(c, enriched, i)["row"]["volume"] is None
    assert preview(c, original.url)["row"]["difficulty"] is None
    filtered = dom(c.get(enriched + "&min_volume=1"))
    assert len(filtered.select("[data-plus]")) == 1
    details = c.get(enriched + "&export=csv").text
    assert "Additional catalog" in details and "Reference" in details
    for invalid in (
        "missing",
        foreign.url.params["catalog"],
        original.url.params["catalog"],
    ):
        assert c.get(str(original.url) + "&measure=" + invalid).status_code == 400
