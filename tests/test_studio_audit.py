from threading import Event

from seo_analysis.app.operations import OPERATIONS
from seo_analysis.core import tools
from seo_analysis.core.artifacts import write_json
from time import monotonic, sleep
from urllib.parse import urlencode

from bs4 import BeautifulSoup
from fastapi.testclient import TestClient

from seo_analysis.storage.history import History
from seo_analysis.ui.studio import create_studio, studio_workspace

ROOT = "/seo/site-audit"
ORIGIN = "http://127.0.0.1:8766"


def test_studio_audit(site, tmp_path, monkeypatch):
    ws = studio_workspace(tmp_path)
    history = History(ws)
    history.add_project("First", website=site.base)
    history.add_project("Second", website="https://example.org")
    site.add("/robots.txt", f"User-agent: *\nSitemap: {site.base}/map")
    site.add("/map", "<urlset>" + "".join(f"<url><loc>{site.base}/{p}</loc></url>"
                                          for p in ("", "later", "redirect")) + "</urlset>")
    site.add("/", '<html><head><link rel="canonical" href="/other"></head><main>Initial</main></html>')
    site.add("/later", "<html><main>Later</main></html>")
    site.add("/redirect", status=301, headers=[("Location", "/later")])
    with TestClient(create_studio(ws), base_url=ORIGIN) as c:
        def dom(path):
            resp = c.get(path)
            assert resp.status_code == 200, resp.text[:300]
            return BeautifulSoup(resp.text, "html.parser")

        cards = dom(ROOT)
        assert "Second" in cards.main.text
        setup = dom(cards.main.select_one("tbody a")["href"])
        token = setup.select_one("input[name=token]")["value"]

        def post(op, **params):
            return c.post(ROOT+"/action", data=dict(project="First", token=token, op=op, **params),
                          headers={"Origin": ORIGIN}, follow_redirects=False)

        def crawl(limit):
            response = post("start", url=site.base, limit=limit, depth=limit, local="on")
            assert response.status_code == 303
            deadline = monotonic()+30
            while monotonic() < deadline:
                resp = c.get(response.headers["location"])
                if "audit" in resp.url.params:
                    return resp.url.params["audit"], dom(str(resp.url))
                sleep(.1)
            raise AssertionError(resp.text[-600:])

        first, issues = crawl(5)
        overview = dom("/seo/dashboard?project=First")
        assert first in overview.select_one(".dash-grid a[href*='site-audit']")["href"]
        assert "%" in overview.select_one(".dash-ring").text
        assert c.get(ROOT+"?project=Second&audit="+first).status_code == 404
        assert "Canonical" in issues.main.text
        pages = dom(issues.main.select_one('a[href*="seo.missing-title"]')["href"])
        page = dom(pages.main.select_one("table a")["href"])
        url = page.select_one("main input[name=url][type=hidden]")["value"]
        import json
        from datetime import datetime, timezone
        from urllib.parse import unquote
        tool=page.select_one("#rendered a")["href"]
        assert unquote(tool).startswith("javascript:(()=>")
        sample=dict(version=1,url=url,observed=datetime.now(timezone.utc).isoformat(),
                    title="<em>New title</em>",heading="Heading",headings=1,canonical=[],description="")
        def compare_browser(**changes):
            return c.post(ROOT+"/rendered",headers={"Origin":ORIGIN},data=dict(project="First",audit=first,url=url,
                          token=token,capture=json.dumps(sample|changes)),follow_redirects=False)
        for changes in (dict(url=url+"?other"),dict(observed="2099-01-01T00:00:00Z"),
                        dict(observed="2026-01-01"),dict(extra="private"),dict(headings=-1)):
            assert compare_browser(**changes).status_code==400
        saved=compare_browser()
        assert saved.status_code==303
        assert compare_browser().headers["location"]==saved.headers["location"]
        result=dom(saved.headers["location"]).select_one("#rendered")
        assert "Different" in result.text and "<em>New title</em>" in result.text and not result.select("em")
        assert c.get(saved.headers["location"].replace("First","Second")).status_code==404
        from seo_analysis.ui.dashboard import save
        source=save(history,"First",dict(property=site.base+"/",start="2026-01-01",end="2026-01-01"),
                    [f"Date,Page,Query,Clicks,Impressions\n2026-01-01,{url},sample,1,10\n".encode()])
        case=c.get("/seo/organic-traffic-insights",params=dict(project="First",source=source,
                   landing_page=url,investigate="sample"))
        assert case.status_code==200
        audit_link=BeautifulSoup(case.content,"html.parser").select_one('#investigation a[href*="audit="]')
        assert first in audit_link["href"] and url in dom(audit_link["href"]).main.text
        from seo_analysis.ui.investigation import subsequent_audit
        task=history.save_task("First","test.follow",site.base+"/",action="Add title",review_context={"audit":first})
        def recheck():
            return subsequent_audit(history,"First",task,history.show,lambda data,name:None)
        assert "Run a comparable" in recheck()["reason"]
        def indexed(ctx, request):
            write_json(ctx.directory / "inspection.json", {
                "url": request.url, "retrieved_at": "2026-03-01", "property": "example",
                "result": {"indexStatusResult": {"lastCrawlTime": "2026-02-25"}}})
            return {"counts": {"urls": 1}}

        monkeypatch.setitem(OPERATIONS, tools.URL_INSPECTION, (OPERATIONS[tools.URL_INSPECTION][0], indexed))
        result = post("inspect", audit=first, url=url)
        evidence = dom(result.headers["location"]).main.text
        assert "2026-03-01" in evidence and "2026-02-25" in evidence
        def performance(ctx, request):
            field = hasattr(request, "target")
            write_json(ctx.directory / "performance.json", {
                "kind": "field" if field else "lab", "status":"available",
                "scope": "url", "form_factor":"PHONE", "device":"mobile",
                "metrics":{"LCP":{"p75" if field else "value": 2345 if field else 1234,"unit":"ms"}}})
            return {"counts":{"metrics":1}}

        for spec, op in [(tools.PAGESPEED,"speed"), (tools.CRUX,"field")]:
            monkeypatch.setitem(OPERATIONS, spec, (OPERATIONS[spec][0], performance))
            result = post(op, audit=first, url=url)
        observed = dom(result.headers["location"]).main.text
        assert "75th percentile" in observed and "2345 ms" in observed
        assert "lab test" in observed and "1234 ms" in observed
        screen=dom(result.headers["location"])
        export=c.get(screen.find("a",string="Export performance history")["href"])
        assert "2345" in export.text and "1234" in export.text and "Missing measurement dates" in export.text
        assert "field p75" in export.text and "lab" in export.text
        assert post("review", audit=first, url=url, rule="fake", status="ignored").status_code == 400
        response = post("review", audit=first, url=url, rule="seo.missing-title", status="reviewed", note="Check title")
        assert "Check title" in str(dom(response.headers["location"]))
        assert "Metadata" in dom(issues.main.select_one('a[href*="section=themes"]')["href"]).main.text
        second, latest = crawl(1)
        compare = dom(latest.main.select_one('a[href*="section=compare"]')["href"])
        assert "Unassessed" in compare.main.text
        audit_list = dom(ROOT+"?order=errors")
        assert "Limited crawl" in audit_list.main.text
        assert "Errors" in audit_list.main.text and "Warnings" in audit_list.main.text
        assert "Unassessed" in dom(audit_list.select_one('tbody a[href*="section=compare"]')["href"]).main.text
        assert "Persistent" in compare.main.text
        assert "Check title" in str(dom(ROOT+"?"+urlencode(dict(project="First",audit=second,url=url))))
        site.add("/", "<html><title>Updated</title><main>Content</main></html>")
        fields = dict(audit=first, rule="seo.missing-title", url=site.base+"/")
        assert post("verify-fix", **fields).status_code == 400
        assert post("verify-fix", **dict(fields,rule="wrong"), local="on").status_code == 400
        response = post("verify-fix", **fields, local="on")
        assert response.status_code == 303
        deadline = monotonic()+30
        while monotonic()<deadline:
            resp = c.get(response.headers["location"])
            if "audit" in resp.url.params:
                break
            sleep(.1)
        assert resp.url.params["base"] == first
        latest = dom(str(resp.url))
        assert "Fixed" in latest.select_one('[aria-label="Repair verification"]').text
        final = dom(latest.main.select_one('a[href*="section=compare"]')["href"])
        assert "Fixed" in final.main.text
        check=recheck()
        assert ("seo.missing-title","Fixed") in check["rules"] and first in check["link"]
        assert int(final.select_one(".tiles article:nth-child(2) strong").text) >= 1
        assert "fixed" in dom(ROOT+"?order=health").main.text
        site.add("/later","<html><title> UPDATED </title><main>Content</main></html>")
        fourth, fresh=crawl(5)
        duplicates=dom(fresh.main.select_one('a[href*="section=duplicates"]')["href"])
        assert "Title / 2 pages" in duplicates.main.text
        assert "Extracted text / 2 pages" in duplicates.main.text
        assert "/redirect" not in duplicates.select_one(".duplicate-group").text
        download=c.get(duplicates.main.find("a",string="Export duplicate pages")["href"])
        assert download.status_code==200 and fourth in download.text and "/later" in download.text
        assert "HTTP" in dom(duplicates.select_one(".duplicate-group a")["href"]).main.text
        _,limited=crawl(1)
        comparison=dom(limited.main.select_one('a[href*="section=compare"]')["href"])
        assert [h.text for h in comparison.select(".duplicate-checks h3")]==[
            "Title / Unassessed","Extracted text / Unassessed"]
        site.add("/later","<html><title>Different</title><main>More content</main></html>")
        last,_=crawl(5)
        comparison=dom(ROOT+"?"+urlencode(dict(project="First",audit=last,section="compare",base=fourth)))
        assert [h.text for h in comparison.select(".duplicate-checks h3")]==[
            "Title / Now distinct","Extracted text / Now distinct"]
        site.add("/",'<html><script type="application/ld+json">{"@type":}</script><main><a href="/later">Read more</a><a href="/later#info">More</a>'
                     '<a href="/redirect">Old</a><a href="/outside">Other</a>'
                     '<a href="https://elsewhere.test/">External</a></main></html>')
        site.add("/later",status=404)
        broken, fresh=crawl(5)
        schema=dom(fresh.main.select_one('a[href*="section=schema"]')["href"])
        invalid=dom(schema.main.find("a",string="Syntax error (1)")["href"])
        page=dom(invalid.select_one('table[aria-label="Structured data"] a')["href"])
        assert "at line 1, column" in page.select_one(".schema-focus").text
        data=c.get(invalid.main.find("a",string="Export JSON-LD observations")["href"])
        assert "invalid JSON-LD" in data.text and "Expecting value" in data.text
        links=dom(fresh.main.select_one('a[href*="section=links"]')["href"])
        assert "HTTP error (2)" in links.main.text and "Unobserved (1)" in links.main.text
        errors=dom(links.main.find("a",string="HTTP error (2)")["href"])
        assert "Read more" in errors.main.text and "elsewhere.test" not in errors.main.text
        export=c.get(errors.main.find("a",string="Export filtered links")["href"])
        assert "Read more" in export.text and "/outside" not in export.text
        def rechecked(limit,expected):
            later,_=crawl(limit)
            comparison=dom(ROOT+"?"+urlencode(dict(project="First",audit=later,section="compare",base=broken)))
            assert comparison.select_one(".schema-checks strong").text==expected
            return [s.text for s in comparison.select(".link-checks strong")]
        assert rechecked(1,"Still invalid")==["Unassessed","Unassessed"]
        site.add("/later","<html><main>Working again</main></html>")
        site.add("/",'<html><script type="application/ld+json">{"@type":"Product"}</script>'
                     '<main><a href="/later">Read more</a><a href="/redirect">Old</a></main></html>')
        assert rechecked(5,"Parses with types")==["Responding","Redirect"]
        site.add("/","<html><main>No more links</main></html>")
        assert rechecked(5,"No blocks remain")==["Link removed","Link removed"]


def test_schema_incomplete_evidence():
    from types import SimpleNamespace
    from seo_analysis.research.audit_schema import observation, recheck_schema

    def page(state="ok", complete=True, blocks=()):
        return SimpleNamespace(url="https://example.test/",fetch_state=state,status=200,rules=[],
                               redirect_count=0,redirect_to="",schema=blocks,schema_complete=complete)
    broken=page(blocks=[dict(state="invalid JSON-LD",types=[])])
    assert observation(page())["status"]=="No blocks"
    assert observation(page(blocks=[dict(state="no typed entity")]))["status"]=="No type"
    for later in ([],[page(complete=False)],[page("ok_truncated")],[page(blocks=[dict(state="parser limit")])]):
        assert list(recheck_schema([broken],later))==[(broken.url,"Unassessed")]


def test_link_coverage_guardrails():
    from types import SimpleNamespace
    from seo_analysis.research.audit_links import links, recheck

    def page(path, status=200, state="ok", hrefs=(), complete=True):
        return SimpleNamespace(url="https://example.test/"+path,fetch_state=state,status=status,
            rules=[],redirect_count=0,redirect_to="",links=hrefs,link_details=(),links_complete=complete)
    source=page("",hrefs=["https://example.test/a","https://example.test/a#top",
                          "https://example.test:bad/a","https://example.test.evil/a"])
    broken=page("a",404,"client_error")
    before=[source,broken]
    assert [r["status"] for r in links(before)]==["HTTP error"]
    assert [r["status"] for r in links([*before,page("a#alt")])]==["Ambiguous"]
    for current in ([source,page("a",None,"robots_disallowed")],[source,page("a",200,"ok_truncated")],
                    [page("",complete=False),page("a")],[source],[source,page("a"),page("a#alt")]):
        assert [r["verdict"] for r in recheck(before,current)]==["Unassessed"]
    assert [r["verdict"] for r in recheck(before,before)]==["Still failing"]


def test_ineligible_peer_cannot_close_overlap():
    from types import SimpleNamespace
    from seo_analysis.ui.site_audit import changes
    def audit(flag, state="ok"):
        return SimpleNamespace(pages=[SimpleNamespace(url=url,status=200,fetch_state=state if url=="b" else "ok",
            redirect_to="",redirect_count=0,words=40,indexability="indexable",content_hash="hash",
            rules=["content.overlap"] if flag else []) for url in ("a","b")])
    before, after = audit(True), audit(False)
    assert {s for _,_,s in changes(before,after)}=={"Fixed"}
    for failed in ("ok_truncated","fetch_error"):
        incomplete = audit(False,failed)
        assert {s for _,_,s in changes(before,incomplete)}=={"Unassessed"}
        assert {s for _,_,s in changes(incomplete,before)}=={"Unassessed"}


def test_cancel_queue(tmp_path):
    ws = studio_workspace(tmp_path)
    for name in ("First", "Second"):
        History(ws).add_project(name)
    app = create_studio(ws)
    started = Event()

    def block(log, cancel):
        started.set()
        cancel.wait(10)
        return type("Result", (), dict(run_id="", status="cancelled"))()

    with TestClient(app, base_url=ORIGIN) as c:
        enqueue, jobs, _ = app.state.audit_queue
        first = enqueue(block, "First")
        assert started.wait(3)
        token = BeautifulSoup(c.get(ROOT+"?project=Second&setup=1").text, "html.parser").select_one("[name=token]")["value"]

        def submit(**fields):
            return c.post(ROOT+"/action", data=dict(token=token, **fields),
                          headers={"Origin": ORIGIN}, follow_redirects=False)

        try:
            form = BeautifulSoup(c.get(ROOT+"?project=Second&setup=1").text, "html.parser")
            assert "AI crawler checks" in form.get_text() and "Always on" in form.get_text()
            assert "max" not in form.select_one('[name="limit"]').attrs
            setup = dict(op="start", project="Second", url="https://example.org", depth=1, limit=50000)
            assert submit(**dict(setup, limit=0)).status_code == 400
            response = submit(**setup)
            assert response.status_code == 303
            assert submit(**setup).status_code == 409
            second = response.headers["location"].split("job=")[1]
            assert submit(project="First", op="cancel", job=second).status_code == 404
            assert submit(project="Second", op="cancel", job=second).status_code == 303
            assert "Cancelled" in c.get(response.headers["location"]).text
        finally:
            jobs[first].cancel.set()


def test_practice_crawl_and_repair(tmp_path):
    from pathlib import Path
    import socket
    from threading import Thread

    import httpx
    import uvicorn

    from seo_analysis.ui.studio import practice_app

    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        port = sock.getsockname()[1]
        app = practice_app(tmp_path, Path("docs/seo-workspace"), port)
        server = uvicorn.Server(uvicorn.Config(app, log_level="error", ws="none"))
        thread = Thread(target=server.run, kwargs={"sockets": [sock]}, daemon=True)
        thread.start()
        try:
            deadline = monotonic() + 10
            while not server.started and monotonic() < deadline:
                sleep(.05)
            assert server.started
            origin = f"http://127.0.0.1:{port}"
            with httpx.Client(base_url=origin, headers={"Origin": origin}, trust_env=False,
                              follow_redirects=True) as client:
                home = BeautifulSoup(client.get("/").text, "html.parser")
                research = home.find("a", string="Research keywords")["href"]
                assert "group-layout" in client.get(research).text
                path = home.find("a", string="Audit a sample site")["href"]
                page = BeautifulSoup(client.get(path).text, "html.parser")
                for op in ("practice-scan", "practice-fix"):
                    form = page.select_one(f'button[value="{op}"]').find_parent("form")
                    data = {i["name"]: i["value"] for i in form.select("input[name]")}
                    result = client.post(form["action"], data=dict(data, op=op))
                    deadline = monotonic() + 30
                    while "audit" not in result.url.params and monotonic() < deadline:
                        result.raise_for_status()
                        sleep(.15)
                        result = client.get(result.url)
                    assert "audit" in result.url.params
                    page = BeautifulSoup(result.text, "html.parser")
                    if op == "practice-scan":
                        issue = page.select_one('a[href*="seo.missing-title"]')
                        assert issue and "Top issues" in page.text
                        affected = BeautifulSoup(client.get(issue["href"]).text, "html.parser")
                        target = affected.select_one("main table a")["href"]
                        assert "Missing" in client.get(target).text
                    else:
                        check = page.select_one('[aria-label="Repair verification"]')
                        assert "Fixed" in check.text and "/practice-site/cars" in check.text
                        dashboard = client.get(check.find("a", string="Return to Dashboard")["href"])
                        assert result.url.params["audit"] in dashboard.text
        finally:
            server.should_exit = True
            thread.join(10)
