from fastapi.testclient import TestClient
from bs4 import BeautifulSoup
from seo_analysis.app.runner import ToolRunner
from seo_analysis.core import tools
from seo_analysis.storage.history import History
from seo_analysis.ui.studio import create_studio, studio_workspace
from seo_analysis.web.crawl import CrawlConfig
from seo_analysis.ui.audit_read import load_audit
import sys
import pytest


def crawl(site, tmp_path, **options):
    ws = studio_workspace(tmp_path)
    History(ws).add_project("Example", website=site.base + "/")
    result = ToolRunner(ws).run(
        tools.AUDIT,
        CrawlConfig.for_audit(
            site.base + "/",
            "",
            kind="website",
            link_crawl=options.pop("link_crawl", True),
            source=site.base + "/",
            allow_local=True,
            delay=0,
            **options,
        ),
        project="Example",
        log=lambda _: None,
    )
    assert result.status in ("succeeded", "partial"), result.warnings
    return ws, result, load_audit(result.out_dir, {"parameters": result.parameters})


def test_browser_sample(site, tmp_path, monkeypatch):
    for key in ("TEMP", "TMP", "TMPDIR"):
        monkeypatch.setenv(key, str(tmp_path))
    pytest.importorskip("playwright")
    site.add("/robots.txt", "User-agent: *\nDisallow: /blocked.js")
    site.add(
        "/",
        '<html><title>Before</title><body><main><script src="/new.js"></script><script src="/blocked.js"></script><script src="https://example.invalid/s.js"></script></main></body></html>',
    )
    site.add(
        "/new.js",
        "document.title='After';document.querySelector('main').insertAdjacentHTML('beforeend','<h1>Rendered</h1>')",
        ctype="application/javascript",
    )
    ws, result, a = crawl(site, tmp_path, render_limit=1)
    obs = a.pages[0].browser
    if (
        obs.get("error", "").startswith("Browser unavailable")
        and sys.platform != "win32"
    ):
        pytest.skip("No sandboxed browser on this host")
    assert obs.get("title") == "After" and obs["heading"] == "Rendered", obs
    assert not site.hits["/blocked.js"] and site.hits["/new.js"] == 1
    with TestClient(create_studio(ws), base_url="http://127.0.0.1:8766") as client:
        for params in [dict(section="javascript"), dict(url=site.base + "/")]:
            resp = client.get(
                "/seo/site-audit",
                params=dict(project="Example", audit=result.run_id, **params),
            )
            assert resp.status_code == 200 and "H1 count" in resp.text


def test_expansion(site, tmp_path):
    site.add(
        "/robots.txt", f"User-agent: *\nDisallow: /private\nSitemap: {site.base}/map"
    )
    site.add(
        "/map",
        "<urlset>"
        + "".join(f"<url><loc>{site.base}/p{i}</loc></url>" for i in range(20))
        + "</urlset>",
    )
    site.add(
        "/",
        '<html><link rel="canonical" href="/preferred"><a href="/private">private</a><a href="/logout">logout</a></html>',
    )
    for i in range(20):
        site.add(f"/p{i}", "<html><title>Page</title></html>")
    for path in ("/preferred", "/orphan"):
        site.add(path, "<html><title>Found</title></html>")
    ws, result, a = crawl(
        site, tmp_path, limit=15, expand=True, seeds=(site.base + "/orphan",)
    )
    assert len(a.pages) == 15
    assert [p.method for p in a.pages[-3:]] == [
        "Canonical",
        "GSC candidate",
        "Internal link",
    ]
    assert a.pages[-1].fetch_state == "robots_disallowed"
    assert not site.hits["/private"] and not site.hits["/logout"]
    with TestClient(create_studio(ws), base_url="http://127.0.0.1:8766") as client:
        for mode in ("outside", "orphans"):
            view = client.get(
                "/seo/site-audit",
                params=dict(
                    project="Example",
                    audit=result.run_id,
                    section="pages",
                    discovery=mode,
                    size=50,
                ),
            )
            table = BeautifulSoup(view.content, "html.parser").select_one(
                ".sa-table tbody"
            )
            assert site.base + "/orphan" in table.text
            if mode == "outside":
                assert (
                    site.base + "/preferred" in table.text and "/p0" not in table.text
                )
            else:
                assert site.base + "/preferred" not in table.text


def test_template_priority_and_scores(site, tmp_path):
    from seo_analysis.research.audit_analysis import analyze
    from seo_analysis.research.audit_priority import enrich
    from test_owned_keywords import sample
    from seo_analysis.ui.dashboard import FILE, TOOL
    from seo_analysis.ui.seo_reports import publish
    import csv, io

    site.add("/robots.txt", "User-agent: *\nAllow: /")
    site.add(
        "/",
        '<html><title>Home</title><meta name="description" content="Home"><h1>Welcome</h1><a href="/blog">B</a><a href="/product/a">A</a><a href="/product/b">B</a></html>',
    )
    for path in ("/product/a", "/product/b", "/blog"):
        category = "single-post" if path == "/blog" else "product"
        site.add(
            path,
            f'<html><title>{path}</title><body class="{category} page-id-8"><main><h1>Item</h1><p>Item copy</p></main></body></html>',
        )
    ws, result, a = crawl(site, tmp_path)
    report = analyze(a)
    hot = site.base + "/product/b"
    enrich(
        report,
        a.pages,
        {
            "values": {
                hot: {"clicks": 100, "impressions": 500},
                site.base + "/": {"clicks": 100, "impressions": 800},
            }
        },
    )
    assert report["health"] == 92.5 and report["weighted_health"] == 95
    group = report["raw"]["seo.missing-meta"]
    assert len(group["clusters"]) == 1 and group["clusters"][0]["count"] == 2
    assert max(group["rows"], key=lambda r: r["priority"])["url"] == hot
    data = sample()
    data["source"]["property"] = site.base + "/"
    data["pages"] = [
        dict(url=hot, date="2026-01-11", clicks=100, impressions=500, rank=3)
    ]
    publish(History(ws), "Example", "sample", TOOL, FILE, data, data["source"], {})
    with TestClient(create_studio(ws), base_url="http://127.0.0.1:8766") as client:
        params = dict(
            project="Example",
            audit=result.run_id,
            section="detail",
            rule="seo.missing-meta",
        )
        dom = BeautifulSoup(
            client.get("/seo/site-audit", params=params).content, "html.parser"
        )
        assert hot in dom.select_one(".sa-detail tbody tr").text
        all_issues = client.get(
            "/seo/site-audit",
            params=dict(project="Example", audit=result.run_id, section="issues"),
        )
        assert "Shared template candidates" in all_issues.text
        href = dom.select_one(".sa-detail a[href*='cluster=']")["href"]
        subset = BeautifulSoup(client.get(href).content, "html.parser")
        assert len(subset.select(".sa-detail tbody tr")) == 2
        export = client.get(href + "&export=csv")
        rows = list(csv.DictReader(io.StringIO(export.content.decode("utf-8-sig"))))
        assert (
            len(rows) == 2 and rows[0]["URL"] == hot and int(rows[0]["Priority"]) == 75
        )
        assert rows[0]["Likely template"] and rows[0]["Commercial signal"]


def test_calibration_controls():
    from seo_analysis.research.audit_priority import outcomes, page_score

    assert (
        page_score([("seo.missing-meta", "Warnings"), ("seo.noindex", "Warnings")])
        == 50
    )
    assert page_score([("content.low_ratio", "Notices")]) == 100
    assert page_score([("crawl.server_error", "Errors")]) == 0
    history = [
        dict(started="2026-01-10", scores={"a": 100, "b": 80, "c": 50, "d": 100}),
        dict(started="2026-01-02", scores={"a": 50, "b": 80, "c": 100, "d": 80}),
    ]
    days = {
        key: {
            f"2026-01-{i:02}": {"clicks": 10 if i < 10 else after} for i in range(3, 18)
        }
        for key, after in [("a", 12), ("b", 10), ("c", 8), ("d", 50)]
    }
    del days["d"]["2026-01-05"]
    traffic = dict(start="2026-01-03", end="2026-01-17", daily=days)
    assert outcomes(history, traffic)["bands"] == [
        ("Improved", 1, 14),
        ("Unchanged", 1, 0),
        ("Declined", 1, -14),
    ]
    assert outcomes(history, dict(traffic, end="2026-01-16")) is None


def test_expand_without_map(site, tmp_path):
    site.add("/", '<html><a href="/linked">Next</a></html>')
    site.add("/linked", "<html><title>Next</title></html>")
    crawl(site, tmp_path, expand=True, link_crawl=False, limit=10)
    assert site.hits["/linked"] == 1


def test_trend_survives_new_gsc_import():
    from seo_analysis.ui.audit_studio import _scope_key, compatible

    old = {"parameters": {"priority_source": "first"}}
    new = {"parameters": {"priority_source": "second"}}
    assert _scope_key(old, trend=True) == _scope_key(new, trend=True)
    assert _scope_key(old, trend=True) != _scope_key({"parameters": {}}, trend=True)
    assert not compatible(old, new)


def test_store_crawl_and_automatic_ai_policy(site, tmp_path):
    site.add("/robots.txt", "User-agent: GPTBot\nDisallow: /product/")
    site.add("/", "<html><title>Shop</title></html>")
    products = [f"/product/{i}" for i in range(520)]
    site.add(
        "/sitemap.xml",
        "<urlset>" + "".join(f"<url><loc>{site.base}{p}</loc></url>" for p in products) + "</urlset>",
        ctype="application/xml",
    )
    for p in products:
        site.add(p, f"<html><title>{p}</title></html>")
    _, result, audit = crawl(site, tmp_path, limit=521, check_guide=False)
    assert len(audit.pages) == 521, result.warnings
    assert all(site.hits[p] == 1 for p in products)
    assert not site.hits["/llms.txt"]
    last = audit.pages[-1].agent_access
    assert len(last) == 7 and not last["GPTBot"]["allowed"] and last["OAI-SearchBot"]["allowed"]


def test_large_store_budgets():
    cfg = CrawlConfig.for_audit("https://example.org", "", limit=50000)
    assert cfg.max_requests > cfg.limit and 25000 < cfg.max_seconds <= 86400
    explicit = CrawlConfig.for_audit("https://example.org", "", limit=50000, max_requests=10, max_seconds=60)
    assert (explicit.max_requests, explicit.max_seconds) == (10, 60)


def test_large_store_inventory(site):
    from seo_analysis.core.network import HttpOrigin
    from seo_analysis.web.discovery import Discovery
    from seo_analysis.web.fetch import Fetcher
    from seo_analysis.web.robots import RobotsPolicy

    count = 12000
    site.add(
        "/sitemap.xml",
        "<urlset>" + "".join(f"<url><loc>{site.base}/item/{i}</loc></url>" for i in range(count)) + "</urlset>",
        ctype="application/xml",
    )
    cfg = CrawlConfig.for_audit(site.base + "/", "", limit=50000, kind="website", link_crawl=True, expand=True)
    fetcher = Fetcher(cfg.user_agent, delay=0, origin=HttpOrigin.from_url(site.base), allow_local=True)
    try:
        inventory = Discovery(cfg, fetcher)
        inventory.discover(RobotsPolicy.allow_all())
        assert len(inventory.queue) == count + 1
        assert len(inventory.extra.listed) == count
        assert not inventory.extra.truncated
    finally:
        fetcher.session.close()
