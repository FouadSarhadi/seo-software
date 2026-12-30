"""End-to-end Site Audit journeys against a real local HTTP server and saved GSC evidence."""

import csv
import json
from io import BytesIO, StringIO
from pathlib import Path

from bs4 import BeautifulSoup
from fastapi.testclient import TestClient
from openpyxl import load_workbook
import pytest

from seo_analysis.app.runner import ToolRunner
from seo_analysis.core import tools
from seo_analysis.research.audit_analysis import analyze
from seo_analysis.storage.history import History
from seo_analysis.ui.audit_read import load_audit
from seo_analysis.ui.audit_studio import choices
from seo_analysis.ui.dashboard import FILE, TOOL
from seo_analysis.ui.seo_reports import publish
from seo_analysis.ui.studio import create_studio, studio_workspace
from seo_analysis.web.crawl import CrawlConfig
from seo_analysis.web.robots import RobotsPolicy
from seo_analysis.web.site_access import access_rules
from test_owned_keywords import sample

ROOT = "/seo/site-audit"
ORIGIN = "http://127.0.0.1:8766"
WEBSITE = "Test"
ERR = "crawl.client_error"
LINK = "links.broken"


def html(title, links=""):
    return (
        f'<html><head><title>{title}</title><meta name="description" content="Test page about {title}"></head>'
        f"<body><main><h1>About {title}</h1><p>More useful words and information about {title}.</p>"
        f"{links}</main></body></html>"
    )


@pytest.fixture
def setup(tmp_path, site):
    ws = studio_workspace(tmp_path)
    history = History(ws)
    for name in (WEBSITE, "Other"):
        history.add_project(name, website=site.base + "/")
    site.add(
        "/robots.txt",
        "User-agent: *\nAllow: /\n\n"
        "User-agent: OAI-SearchBot\nDisallow: /docs/\nAllow: /docs/open\n"
        "User-agent: Google-Extended\nDisallow: /\n"
        "User-agent: GPTBot\nDisallow: /bad\n",
        ctype="text/plain",
    )
    site.add(
        "/",
        html(
            "Oil",
            '<a href="docs/item">Olives</a><a href="docs/open">Open</a>'
            '<a href="bad-a">Old page</a><a href="bad-a#part">Same link twice</a>'
            '<a href="bad-b">Discontinued</a>',
        ),
    )
    site.add("/docs/item", html("Cooking"))
    site.add("/docs/open", html("Healthy"))
    site.add("/bad-a", "Missing page", status=404)
    site.add("/bad-b", "More missing", status=404)

    def run(limit=10, guide=True):
        config = CrawlConfig(
            site.base + "/",
            "",
            source=site.base + "/",
            kind="website",
            link_crawl=True,
            limit=limit,
            max_depth=2,
            allow_local=True,
            delay=0,
            check_guide=guide,
        )
        result = ToolRunner(ws).run(
            tools.AUDIT, config, project=WEBSITE, log=lambda _: None
        )
        assert result.status in ("succeeded", "partial")
        return result

    return ws, history, run


def page(resp):
    assert resp.status_code == 200, resp.text[:280]
    dom = BeautifulSoup(resp.content, "html.parser")
    assert dom.main
    return dom.main


def detail(run):
    root = Path(run.out_dir)
    return load_audit(root, json.loads((root / "run.json").read_text("utf8")))


def sheet(resp):
    assert resp.status_code == 200, resp.text[:180]
    return list(csv.DictReader(StringIO(resp.content.decode("utf-8-sig"))))


def test_measurements_and_agent_scope(site, setup):
    ws, _, run = setup
    result = run()
    audit = detail(result)
    access = json.loads((Path(result.out_dir) / "site_access.json").read_text("utf8"))
    report = analyze(audit, access)
    assert site.hits["/llms.txt"] == 1 and site.hits["/robots.txt"] == 1
    assert report["guide"]["state"] == "missing"
    assert report["raw"]["ai.llms_missing"]["count"] == 1
    assert report["raw"][ERR]["count"] == 2 and report["raw"][ERR]["successes"] == 3
    assert report["raw"][LINK]["count"] == 2 and report["raw"][LINK]["successes"] == 2
    assert report["errors"] == 4 and report["counts"]["Errors"] == 2
    assert report["states"]["Broken"] == 2 and sum(report["states"].values()) == 5
    assert {r["target"] for r in report["raw"][LINK]["rows"]} == {
        site.base + "/bad-a",
        site.base + "/bad-b",
    }
    assert (
        report["ai_tested"] == 5
        and report["ai_passed"] == 2
        and report["ai_health"] == 40
    )
    assert report["metrics"]["internal"]["value"] == 50
    assert report["metrics"]["performance"]["total"] == 3
    assert report["scored"] == 5 and report["health"] == 40
    bot = {b["name"]: b for b in report["agents"]}
    assert bot["Googlebot"]["count"] == 0 and bot["Google-Extended"]["count"] == 5
    assert bot["OAI-SearchBot"]["urls"] == [site.base + "/docs/item"]
    assert bot["GPTBot"]["count"] == 2
    assert report["raw"]["ai.search_blocked"]["count"] == 1
    # Old crawls and incomplete access data do not count as successful checks.
    for p in audit.pages:
        p.agent_access = {}
        p.header_ms = None
    legacy = analyze(audit)
    assert (
        legacy["ai_health"] is None
        and legacy["metrics"]["performance"]["value"] is None
    )
    assert all(b["count"] is None for b in legacy["agents"])
    assert "ai.llms_missing" not in legacy["raw"]
    run(guide=False)
    assert site.hits["/llms.txt"] == 1
    site.add("/llms.txt", "# About this website\n\n> Useful pages", ctype="text/plain")
    guide = run()
    assert (
        json.loads((Path(guide.out_dir) / "site_access.json").read_text("utf8"))[
            "guide"
        ]["state"]
        == "found"
    )


def test_bot_matching_prioritizes_specific_rules_and_unknown():
    rules = RobotsPolicy.parse(
        "User-agent: *\nDisallow: /\n"
        "User-agent: Googlebot\nDisallow:\n"
        "User-agent: OAI-SearchBot\nDisallow: /secret/\nAllow: /secret/public$\n"
    )
    access = access_rules(rules, "https://example.test/secret/public")
    assert access["Googlebot"]["allowed"] and access["OAI-SearchBot"]["allowed"]
    assert not access["Bingbot"]["allowed"] and not access["Google-Extended"]["allowed"]
    assert not access_rules(rules, "https://example.test/secret/public/path")[
        "OAI-SearchBot"
    ]["allowed"]
    assert (
        access_rules(RobotsPolicy.allow_all(available=False), "https://example.test/")
        == {}
    )


def seed_gsc(history, site):
    data = sample()
    data["source"]["property"] = site.base + "/"

    def stat(url, day, n):
        return dict(
            url=site.base + url, date=f"2026-01-{day}", clicks=n, impressions=75, rank=7
        )

    data["pages"] = [
        stat("/bad-a", 13, 4),
        stat("/bad-a", 14, 3),
        stat("/bad-b/?x=1", 14, 18),
        stat("/docs/item", 14, 0),
        stat("/docs/open", 12, 1),
        stat("/docs/open", 12, 2),
    ]
    return publish(
        history,
        WEBSITE,
        "synthetic-gsc",
        TOOL,
        FILE,
        data,
        data["source"],
        {"queries": 17},
    )


def test_reports_clicks_filter_export_and_decisions(site, setup):
    ws, history, run = setup
    first = run()
    rid = first.run_id
    source = seed_gsc(history, site)
    base = dict(project=WEBSITE, audit=rid)
    with TestClient(
        create_studio(ws), base_url=ORIGIN, headers={"Origin": ORIGIN}
    ) as client:

        def get(section="overview", **kwargs):
            return client.get(ROOT, params=base | dict(section=section) | kwargs)

        def view(section="overview", **kwargs):
            return page(get(section, **kwargs))

        def issue(key=ERR, **kwargs):
            return view("detail", rule=key, **kwargs)

        home = view()
        assert len(home.select(".sa-tabs a")) == 7
        assert len(home.select(".sa-gauge")) == 2
        assert len(home.select(".sa-themes article")) == 8
        assert home.select_one(".sa-plot.error .sa-num").text == "4"
        assert get("issues", project="Other").status_code == 404
        assert get("detail", rule="made.up").status_code == 404
        for panel in (
            "issues",
            "access",
            "statistics",
            "progress",
            "compare",
            "javascript",
            "pages",
            "links",
            "duplicates",
            "themes",
            "schema",
        ):
            screen = view(panel)
            assert screen.select_one(".sa-tabs [aria-current]")
        assert (
            "/docs/item"
            in view("pages", agent="OAI-SearchBot").select_one(".sa-table tbody").text
        )
        assert len(view("pages", branch="/docs/").select(".sa-table tbody tr")) == 2
        assert len(view("pages", status="Broken").select(".sa-table tbody tr")) == 2
        errors = view("issues", severity="Errors")
        assert len(errors.select(".sa-issue-row")) == 2
        assert not errors.select(".sa-section.Warnings")
        assert (
            len(view("issues", q="4XX", severity="Errors").select(".sa-issue-row")) == 1
        )
        assert "llms.txt" in view("issues", theme="AI Search", severity="Notices").text
        detail_page = issue()
        assert source in str(detail_page.select_one(".sa-gsc"))
        assert len(detail_page.select("tr td .sa-code.sa-bad")) == 2
        assert len(detail_page.select(".sa-detail tbody a[target=_blank]")) == 2
        assert "404" in detail_page.select_one(".sa-repair").text
        assert (
            "2 pages returned 4XX" in detail_page.select_one("#sa-share textarea").text
        )
        selected = detail_page.select_one("input[name=pick]")["value"]
        token = home.select_one("input[name=token]")["value"]

        def action(op, rule=ERR, item=selected, **kwargs):
            return client.post(
                ROOT + "/action",
                data=base | dict(op=op, token=token, rule=rule, item=item) | kwargs,
            )

        assert action("hide", item="unknown").status_code == 400
        assert action("hide", project="Other").status_code == 404
        assert action("hide", token="invalid").status_code in (400, 403)
        result = sheet(get("detail", rule=ERR, export="csv", audit_sort="clicks"))
        assert len(result) == 2
        assert result[0]["GSC clicks"] == "7" and result[0]["GSC impressions"] == "150"
        assert (
            result[0]["GSC start"] == "2026-01-01"
            and result[0]["GSC end"] == "2026-01-14"
        )
        assert result[1]["GSC clicks"] == ""
        links = sheet(
            get("detail", rule=LINK, target=site.base + "/bad-a", export="csv")
        )
        assert (
            len(links) == 1
            and links[0]["URL"] == site.base + "/"
            and links[0]["Anchor"] == "Old page"
        )
        assert len(sheet(get("detail", rule=ERR, export="csv", pick=selected))) == 1
        assert (
            get("detail", rule=ERR, q="bad-b", export="csv", pick=selected).status_code
            == 400
        )
        assert get("detail", rule=ERR, export="pdf").status_code == 400
        xlsx = get("detail", rule=ERR, q="bad-a", export="xlsx")
        book = load_workbook(BytesIO(xlsx.content), read_only=True)
        rows = list(book.active.values)
        book.close()
        assert len(rows) == 2 and site.base + "/bad-a" in rows[1] and 404 in rows[1]
        pages = sheet(get("pages", page_export="csv", branch="/docs/"))
        assert len(pages) == 2
        assert {p["URL"]: p["GSC clicks"] for p in pages} == {
            site.base + "/docs/item": "0",
            site.base + "/docs/open": "",
        }
        assert len(choices(history, WEBSITE)[1]) == 0
        assert len(page(action("hide")).select(".sa-detail [name=pick]")) == 1
        assert issue(hidden=1).select_one("[name=pick]")["value"] == selected
        assert view().select_one(".sa-plot.error .sa-num").text == "4"
        assert len(sheet(get("detail", rule=ERR, export="csv"))) == 1
        assert len(page(action("unhide")).select(".sa-detail [name=pick]")) == 2
        for _ in range(2):
            assert "View task" in page(action("task")).text
        assert len(history.tasks(WEBSITE)) == 1
        assert "Restore check" in page(action("exclude")).text
        assert view().select_one(".sa-plot.error .sa-num").text == "2"
        assert len(view("issues", show="excluded").select(".sa-issue-row")) == 1
        assert page(action("include")).select_one('[value="exclude"]')
        assert view().select_one(".sa-plot.error .sa-num").text == "4"
        assert choices(history, "Other") == choices(history, WEBSITE) == (set(), set())
        # Hide just this version. Changing the observed status is new evidence.
        action("hide")
        site.add("/bad-a", "Gone", status=410)
        site.add("/bad-b", html("New location"))
        next_id = run().run_id
        changed = issue(audit=next_id)
        assert len(changed.select(".sa-detail [name=pick]")) == 1
        assert "410" in changed.select_one(".sa-detail tbody").text
        assert len(view("progress", audit=next_id).select(".sa-table tbody tr")) == 2
        assert (
            len(
                view("progress", audit=run(limit=1).run_id).select(".sa-table tbody tr")
            )
            == 1
        )
        assert len(issue().select(".sa-detail [name=pick]")) == 1


def test_website_sample_prioritizes_only_live_sitemap_members(site, setup):
    from seo_analysis.ui.audit_studio import priority_pages

    ws, _, _ = setup
    site.add("/robots.txt", f"User-agent: *\nAllow: /\nSitemap: {site.base}/index.xml")
    site.add(
        "/index.xml",
        "<sitemapindex>"
        + "".join(
            f"<sitemap><loc>{site.base}/{key}.xml</loc></sitemap>"
            for key in ("posts", "pages")
        )
        + "</sitemapindex>",
    )
    for key in ("posts", "pages"):
        site.add(
            "/" + key + ".xml",
            "<urlset>"
            + "".join(f"<url><loc>{site.base}/{key}/{n}</loc></url>" for n in range(10))
            + "</urlset>",
        )
        for n in range(10):
            site.add(f"/{key}/{n}", html(f"{key} {n}"))
    site.add("/", html("Start"))
    traffic = {
        "values": {
            k: {"clicks": n}
            for k, n in [
                ("https://example.test/other", 999),
                (site.base + "/path?query=x", 99),
                (site.base + "/unused", 50),
                (site.base + "/posts/9", 30),
                (site.base + "/pages/9", 20),
                (site.base + "/posts/8", 10),
            ]
        }
    }
    seeds = priority_pages(traffic, site.base + "/")
    assert len(seeds) == 4
    result = ToolRunner(ws).run(
        tools.AUDIT,
        CrawlConfig(
            site.base + "/",
            "",
            source=site.base + "/",
            kind="website",
            link_crawl=True,
            allow_local=True,
            limit=8,
            delay=0,
            seeds=seeds,
            priority_source="fixture",
        ),
        project=WEBSITE,
        log=lambda _: None,
    )
    assert result.status == "partial"
    assert [p.url.removeprefix(site.base) for p in detail(result).pages] == [
        "/",
        "/posts/9",
        "/pages/9",
        "/posts/0",
        "/pages/0",
        "/posts/1",
        "/pages/1",
        "/posts/2",
    ]
    assert site.hits["/unused"] == 0 and site.hits["/path"] == 0


def test_redirect_final_directives_and_template_ratio(site, setup):
    ws, _, run = setup
    site.add("/", html("Start", '<a href="/old">Old</a>' + "<!--" + "x" * 5000 + "-->"))
    site.redirect("/old", "/final")
    site.add(
        "/final",
        html("Final").replace("<head>", '<head><meta name="robots" content="noindex">'),
    )
    result = run()
    audit = detail(result)
    report = analyze(audit)
    assert report["raw"]["content.low_ratio"]["count"] == 1
    assert report["raw"]["content.low_ratio"]["check"].severity == "Notices"
    assert report["health"] == 75
    assert report["raw"]["seo.noindex"]["successes"] == 1
    assert report["raw"]["seo.redirect"]["successes"] == 1
    with TestClient(create_studio(ws), base_url=ORIGIN) as client:
        params = dict(project=WEBSITE, audit=result.run_id, section="pages")
        entries = sheet(client.get(ROOT, params=params | dict(page_export="csv")))
        redirect = next(r for r in entries if r["URL"].endswith("/old"))
        assert redirect["HTTP"] == "200" and redirect["First HTTP"] == "301"
        assert redirect["Final URL"] == site.base + "/final"
        detail_params = params | dict(section="detail", rule="seo.noindex")
        issue = page(client.get(ROOT, params=detail_params))
        assert site.base + "/final" in issue.select_one(".sa-detail tbody").text
        (record,) = sheet(client.get(ROOT, params=detail_params | dict(export="csv")))
        assert (
            record["Source first HTTP"] == "301"
            and record["Source final URL"] == site.base + "/final"
        )


def test_clicks_on_declared_canonical_stay_separate(site, setup):
    ws, history, run = setup
    site.add("/", html("Home", '<a href="/docs/item">Item</a>'))
    site.add(
        "/docs/item",
        html("Item").replace(
            "<head>", f'<head><link rel="canonical" href="{site.base}/bad-a">'
        ),
    )
    result = run()
    seed_gsc(history, site)
    assert not site.hits["/bad-a"]
    with TestClient(create_studio(ws), base_url=ORIGIN) as client:
        params = dict(
            project=WEBSITE, audit=result.run_id, section="detail", rule="seo.canonical"
        )
        view = page(client.get(ROOT, params=params))
        assert "Destination GSC clicks · 7" in view.select_one(".sa-detail tbody").text
        (record,) = sheet(client.get(ROOT, params=params | dict(export="csv")))
        assert record["GSC clicks"] == "0"
        assert record["Redirect or canonical URL"] == site.base + "/bad-a"
        assert record["Destination GSC clicks"] == "7"
        assert record["Destination GSC impressions"] == "150"
