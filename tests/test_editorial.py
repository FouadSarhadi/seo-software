from pathlib import Path
from urllib.parse import parse_qs, urlsplit

from bs4 import BeautifulSoup
from fastapi.testclient import TestClient

from seo_analysis.app.runner import ToolRunner
from seo_analysis.core import tools
from seo_analysis.research.editorial import checks, clusters
from seo_analysis.research.observation_bundle import ObservationBundle
from seo_analysis.storage.history import History
from seo_analysis.ui.seo_reports import save_bundle
from seo_analysis.ui.studio import create_studio, studio_workspace
from seo_analysis.web.crawl import CrawlConfig


DOCS = Path(__file__).parents[1]/"docs/seo-workspace"
ORIGIN = "http://127.0.0.1:8766"


def test_editorial(site,tmp_path):
    ws = studio_workspace(tmp_path)
    history = History(ws)
    history.add_project("QA")
    history.add_project("Other")
    bundle = ObservationBundle.model_validate_json((DOCS/"example-editorial.json").read_bytes())
    for c in bundle.captures:
        for r in c.results:
            r.url = r.url.replace("https://alpha.test/post",site.base+"/ref")
    from seo_analysis.research.observation_bundle import payload_digest, Result
    bundle.captures[0].results.append(Result(id="our",kind="organic",url=site.base+"/red",rank=6))
    paired = {c.query:c for c in bundle.captures[:2]}
    assert len(clusters(paired)) == 2  # two of five URLs overlap
    del bundle.captures[0].results[2]
    assert len(clusters(paired)) == 1  # two of four URLs overlap
    bundle.captures_sha256 = payload_digest(bundle.captures)
    rid = save_bundle(history,"QA",bundle)
    site.add("/robots.txt","User-agent: *")
    site.add("/ref","<html><main>Read the red car reference manual.</main></html>")
    site.add("/red","<html><main>A red car.</main></html>")

    def crawl(paths):
        site.add("/map","<urlset>"+"".join(f"<url><loc>{site.base}/{p}</loc></url>" for p in paths)+"</urlset>")
        return ToolRunner(ws).run(tools.AUDIT,CrawlConfig(site.base+"/map","",delay=0,allow_local=True),
                                  project="QA",log=lambda _:None).run_id

    first = crawl(["ref","red"])
    with TestClient(create_studio(ws),base_url=ORIGIN,headers={"Origin":ORIGIN}) as c:
        def dom(resp):
            assert resp.status_code==200,resp.text[:400]
            return BeautifulSoup(resp.text,"html.parser").main

        strategy = "/seo/keyword-strategy-builder?project=QA&dataset="+rid
        page = dom(c.get(strategy))
        assert "2 shared URLs" in page.text
        href = page.find("a",string="red car").find_parent("tr").find("a",string="Build template")["href"]
        form = dom(c.get(href))
        assert form.textarea.text=="red car\nred car guide"
        args = {k:v[0] for k,v in parse_qs(urlsplit(href).query).items() if k!="group"}
        args.update(terms=form.textarea.text,target=site.base+"/red",crawl=first)
        preview = dom(c.get("/seo/seo-content-template",params=dict(args,preview=1)))
        assert "reference manual" in preview.text
        token = preview.select_one("[name=token]")["value"]

        def post(op,**fields):
            return c.post("/seo/content/action",data=dict(op=op,token=token,**fields))

        created = post("create",**args)
        assert "reference manual" in dom(created).text
        doc = created.url.params["doc"]
        assert site.base+"/red" in dom(c.get(strategy+"&layout=map")).text
        data = dict(doc=doc,project="QA",title="Red car",body="A red car.")
        assert post("auto",base=1,**data).json()["version"]==2
        assert post("auto",base=1,**data).status_code==409
        assert post("auto",base=2,**data).json()["version"]==2
        data["body"] = "Read the red car guide."
        assert post("auto",base=2,**data).json()["version"]==3
        assert "Gained phrases · red car guide" in dom(c.get(created.url)).text
        assert "A red car." in dom(c.get(str(created.url)+"&version=2")).textarea.text
        assert c.get(str(created.url).replace("project=QA","project=Other")).status_code==404
        assert post("create",**(args|{"project":"Other"})).status_code==404
        checker="/seo/on-page-seo-checker?project=QA&doc="+doc
        page=dom(c.get(checker+"&crawl="+first))
        idea=page.select_one("input[name=idea]")["value"]
        dom(post("task",doc=doc,project="QA",crawl=first,idea=idea))
        assert history.tasks("QA")[0]["action"]==idea
        site.add("/red","<html><title>Red car guide</title><main>Read the red car guide.</main></html>")
        second=crawl(["red"])
        assert "Gained phrases · red car guide" in dom(c.get(checker+"&crawl="+second+"&baseline="+first)).text
        assert "No longer flagged" in dom(c.get(checker+"&crawl="+second+"&baseline="+first)).text
        limited=crawl(["ref"])
        assert "Unassessed" in dom(c.get(checker+"&crawl="+limited+"&baseline="+first)).text
        response=c.post("/seo/discovery/import",data=dict(project="QA",token=token,engine="Google",language="en",
                        device="mobile",market="IR",observed="2026-01-02"),
                        files={"file":("discovery.csv",(DOCS/"example-discovery.csv").read_bytes())})
        source=response.url.params["source"]
        for _ in range(2):
            assert "Cycle" in dom(post("collect",project="QA",source=source,seed="car",pick="6")).text
        assert len(history.brief_items("QA"))==1
    with TestClient(create_studio(ws),base_url=ORIGIN) as reopened:
        assert data["body"] in dom(reopened.get(created.url)).textarea.text


def test_persian():
    result=checks("خرید کتاب","خريد كتاب؟ "+"واژه "*31,["خرید کتاب","کتابخانه"])
    assert result["covered"]==["خرید کتاب"] and result["long"]==1
