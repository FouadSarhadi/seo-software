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
    site.add("/ref","<html><h1>Overview</h1><h2>Options</h2><main>Read the red car reference manual.</main></html>")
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
        assert "red car guide" in c.get(strategy+"&download=1").text
        href = page.find("a",string="red car").find_parent("tr").find("a",string="Build template")["href"]
        form = dom(c.get(href))
        assert form.textarea.text=="red car\nred car guide"
        args = {k:v[0] for k,v in parse_qs(urlsplit(href).query).items() if k!="group"}
        args.update(terms=form.textarea.text,target=site.base+"/red",crawl=first)
        preview = dom(c.get("/seo/seo-content-template",params=dict(args,preview=1)))
        assert "reference manual" in preview.text
        assert "Options" in preview.text and "tokens per sentence" in preview.text
        from docx import Document
        from io import BytesIO
        word = c.get(preview.find("a",string="Export editable brief")["href"])
        assert word.status_code==200 and "content-brief.docx" in word.headers["content-disposition"]
        content = [p.text for p in Document(BytesIO(word.content)).paragraphs]
        assert content.index("H1 / Overview")<content.index("H2 / Options")
        assert site.base+"/red" in content and site.base+"/ref" in content
        assert any("Distinct pages with text / 1" in p for p in content)
        exported = c.get(preview.find("a",string="Export brief evidence")["href"])
        assert "reference manual" in exported.text and "Capture" in exported.text
        token = preview.select_one("[name=token]")["value"]

        def post(op,**fields):
            return c.post("/seo/content/action",data=dict(op=op,token=token,**fields))

        entry = dom(c.get("/seo/seo-writing-assistant?project=QA"))
        assert entry.select_one("#writer-entry #draft-file")
        text = "\u0645\u06cc\u200c\u0631\u0648\u0645\u061f\r\n" + "word "*31
        fields = dict(project="QA",target=site.base+"/import",terms="word")
        for invalid in ("a\x00b","a"*150001):
            assert post("import",body=invalid,**fields).status_code==400
        imported = post("import",body=text,**fields)
        reopened = dom(c.get(imported.url))
        download=reopened.select_one("#formatted-download")["href"]
        exported=BeautifulSoup(c.get(download+"&language=fa").content,"html.parser")
        assert exported.html["lang"]=="fa" and exported.html["dir"]=="auto"
        assert c.get(download+"&language=other").status_code==400
        assert reopened.select_one("#draft-form textarea").text==text.replace("\r\n","\n")
        assert reopened.select_one("#passage-review mark").text==text.splitlines()[1].strip()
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
        bulk=dict(project="QA",name="Cars",domain=urlsplit(site.base).hostname,crawl=first,
                  assignments="red car reference\nred car\nblue bike | "+site.base+"/red")
        receipt=post("campaign",**bulk)
        campaign=dom(receipt)
        assert "Tied matches" in campaign.text and "Body" in campaign.text and "Assigned" in campaign.text
        assert len(campaign.select("table[aria-label='Page priorities'] tbody tr"))==3
        assert post("campaign",**bulk).url==receipt.url
        assert post("campaign",**(bulk|dict(assignments="car | https://outside.test/"))).status_code==400
        assert post("campaign",**(bulk|dict(project="Other"))).status_code==404
        assert c.get(str(receipt.url).replace("QA","Other")).status_code==404
        assert "Confirm assignment" in dom(c.get(campaign.find("a",string="Prepare brief")["href"])).text
        page=dom(c.get(checker+"&crawl="+first))
        idea=page.select_one("input[name=idea]")["value"]
        dom(post("task",doc=doc,project="QA",crawl=first,idea=idea))
        assert history.tasks("QA")[0]["action"]==idea
        site.add("/red","<html><title>Red car guide</title><main>Read the red car guide.</main></html>")
        second=crawl(["red"])
        assert "Gained phrases · red car guide" in dom(c.get(checker+"&crawl="+second+"&baseline="+first)).text
        assert "No longer flagged" in dom(c.get(checker+"&crawl="+second+"&baseline="+first)).text
        limited=crawl(["ref"])
        revisited=dom(c.get("/seo/on-page-seo-checker",params=dict(project="QA",campaign=receipt.url.params["campaign"],
                      crawl=limited,priority="Unassessed")))
        assert len(revisited.select("table[aria-label='Page priorities'] tbody tr"))==1
        export=c.get(revisited.find("a",string="Export assignments CSV")["href"]).text
        assert "blue bike" in export and "red car reference" not in export
        cleared=dom(c.get("/seo/on-page-seo-checker",params=dict(project="QA",campaign=receipt.url.params["campaign"],
                                                                  crawl="",priority="Unassessed")))
        export=c.get(cleared.find("a",string="Export assignments CSV")["href"]).text
        assert "blue bike" in export and "red car reference" in export and "Tied matches" not in export
        assert "Unassessed" in dom(c.get(checker+"&crawl="+limited+"&baseline="+first)).text
        response=c.post("/seo/discovery/import",data=dict(project="QA",token=token,engine="Google",language="en",
                        device="mobile",market="IR",observed="2026-01-02"),
                        files={"file":("discovery.csv",(DOCS/"example-discovery.csv").read_bytes())})
        source=response.url.params["source"]
        lookup=dict(project="QA",lookup=1,seed="car",market="ir",domain=urlsplit(site.base).hostname,crawl=second)
        topics="/seo/topic-research"
        found=dom(c.get(topics,params=lookup))
        assert "car red" in found.text and "1 matching titles" in found.text
        missing=dom(c.get(topics,params=lookup|dict(market="US")))
        assert "No matching topic" in missing.text and "car red" not in missing.text
        intake=dom(c.get(missing.find("a",string="Import related searches or questions")["href"]))
        assert intake.select_one('input[name=market]')["value"]=="US"
        assert intake.select_one('input[name=seed]')["value"]=="car"
        assert not intake.select_one('select[name=source] option[selected]')
        us=c.post("/seo/discovery/import",data=dict(project="QA",token=token,engine="Google",language="en",
                  device="mobile",market="US",observed="2026-01-03",seed="car"),
                  files={"file":("us.csv",b"parent,child,surface,state\ncar,car green,related,observed\n")})
        assert us.url.params["source"]!=source
        us_result=dom(c.get(topics,params=lookup|dict(market="US")))
        assert "car green" in us_result.text and "car red" not in us_result.text
        assert "car green" not in dom(c.get(topics,params=lookup)).text
        assert c.get(topics,params=lookup|dict(project="Other")).status_code==404
        assert c.get(topics,params=lookup|dict(domain="example.test/a")).status_code==400
        assert "0 successful pages" in dom(c.get(topics,params=lookup|dict(domain="other.test"))).text
        for _ in range(2):
            assert "Cycle" in dom(post("collect",project="QA",source=source,seed="car",pick="6")).text
        assert len(history.brief_items("QA"))==1
        shared="Read the red car reference manual before choosing a shade"
        site.add("/passage",f"<html><main>{shared}</main></html>")
        site.add("/self",f"<html><main>{shared}</main></html>")
        corpus=crawl(["passage","self","red"])
        article=post("import",project="QA",target=site.base+"/self",terms="red car",body=shared)
        path=str(article.url)+"&corpus="+corpus
        panel=dom(c.get(path)).select_one("#overlap-result")
        assert "3 of 3" in panel.text and "1 of 1 checked pages" in panel.text
        assert "Target or redirect to target" in panel.text
        assert len(panel.select(".draft-source"))==1
        assert "/passage" in dom(c.get(panel.find("a",string="Open source evidence")["href"])).text
        download=c.get(panel.find("a",string="Export matching sources")["href"])
        assert "/passage" in download.text and corpus in download.text
        assert c.get(str(article.url)+"&corpus="+rid).status_code==404
        assert post("auto",project="QA",doc=article.url.params["doc"],base=1,title="red",body="new text").is_success
        assert "Write at least 8 words" in dom(c.get(path)).text
        assert "3 of 3" in dom(c.get(path+"&version=1")).text
    with TestClient(create_studio(ws),base_url=ORIGIN) as reopened:
        assert data["body"] in dom(reopened.get(created.url)).textarea.text


def test_persian_source_overlap(tmp_path):
    import json
    from seo_analysis.research.draft_overlap import review
    body="\U0001f4d6 \u062e\u0631\u06cc\u062f\u200c\u06a9\u062a\u0627\u0628 one two three four five six"
    source=body.replace("\u06cc","\u064a").replace("\u06a9","\u0643").replace("\u200c"," ")
    record=dict(url="https://example.test/a",text=source,final_status=200,fetch_state="ok")
    target="https://example.test/b"
    rows=[record,record,dict(record,url=target),dict(record,url=target+"x",final_url=target),
          dict(record,url=target+"y",fetch_state="ok_truncated"),dict(record,url=target+"z")]
    file=tmp_path/"snapshot.jsonl"
    file.write_text("\n".join(map(json.dumps,rows)),encoding="utf8")
    result=review(body,target,file)
    assert result["total"]==result["matched"]==1 and result["eligible"]==2
    assert len(result["rows"])==2 and sum(result["skipped"].values())==4
    first=result["rows"][0]
    assert first["start"]==3 and first["draft"]==body[2:] and first["source"]==source[2:]
    assert not review("short",target,file)["total"]


def test_topic_dedup_and_capture_isolation():
    from seo_analysis.research.questions import topic_ideas
    rows=[dict(row=i,seed=tag,parent=parent,child=child,surface=feature)
          for i,(tag,parent,child,feature) in enumerate([
              ("A","A","First","related"),("A","First","A","related"),
              ("A","First","third","paa"),("A","A","third","related"),
              ("B","A","other","related")],1)]
    ideas,skipped=topic_ideas(rows,"A")
    assert [r["child"] for r in ideas]==["First","third"] and skipped==2
    filtered,_=topic_ideas(rows,"A",surface="paa")
    assert filtered[0]["path"]==("A","First","third")
    assert len(topic_ideas(rows,"A",saved={"3"},favorites_only=True)[0])==1


def test_phrase_review_selection():
    body="\U0001f4d6 \u062e\u0631\u064a\u062f\u200c\u0643\u062a\u0627\u0628. \u062e\u0631\u06cc\u062f \u06a9\u062a\u0627\u0628"
    phrase="\u062e\u0631\u06cc\u062f \u06a9\u062a\u0627\u0628"
    row=checks(phrase,body,[phrase])["phrases"][0]
    assert row["count"]==2 and row["title"]
    data=body.encode("utf-16-le")
    assert [data[2*a:2*b].decode("utf-16-le") for a,b in row["spans"]]==[body[2:11],phrase]
    assert checks("", "red. Car",["red car"])["covered"]==[]
    assert not checks("", "",["term"])["ideas"]
    repeated=checks("", "word "*45,["word"])["phrases"][0]
    assert repeated["count"]==45 and len(repeated["spans"])==25
    from seo_analysis.research.editorial import formatted
    assert len(BeautifulSoup(formatted("- a\n- b\n## c"),"html.parser").select("ul > li"))==2


def test_persian():
    result=checks("خرید کتاب","خريد كتاب؟ "+"واژه "*31,["خرید کتاب","کتابخانه"])
    assert result["covered"]==["خرید کتاب"] and result["long"]==1


def test_list_preview_and_plan(tmp_path):
    from seo_analysis.storage.keyword_store import KeywordStore
    from seo_analysis.storage.editorial import load_plan
    ws=studio_workspace(tmp_path)
    history=History(ws)
    history.add_project("Editorial")
    history.add_project("Other")
    store=KeywordStore(history)
    store.create_list("Editorial","Cars","IR",[(q,"") for q in ["red car","red car guide","red cars"]])
    store.create_list("Editorial","Foreign","US",[("red car","")])
    rid=save_bundle(history,"Editorial",ObservationBundle.model_validate_json(
        (DOCS/"example-editorial.json").read_bytes()))
    with TestClient(create_studio(ws),base_url=ORIGIN,headers={"Origin":ORIGIN}) as client:
        def dom(response):
            assert response.status_code==200,response.text[:200]
            return BeautifulSoup(response.text,"html.parser").main
        saved=dom(client.get("/seo/saved-keywords?project=Editorial&list=Cars"))
        link=saved.find("a",string="Plan entire list")["href"]
        assert client.get(link.replace("Editorial","Other")).status_code==404
        def fields(page):
            form=page.find("button",string="Create plan from list").parent
            return {i["name"]:i["value"] for i in form.select("input")}
        def create(data):
            return client.post("/seo/content/action",data=data)
        selection=dict(project="Editorial",token=saved.select_one("[name=token]")["value"],
                       op="list-brief",list="Cars",term=["red car","red cars"])
        assert create(dict(selection,term=["red car","foreign"])).status_code==400
        assert not history.brief_items("Editorial")
        assert "red cars" in dom(create(selection)).select_one("#project-brief").text
        history.set_brief_note("Editorial","red cars","review")
        create(selection)
        assert {b["query"]:b["note"] for b in history.brief_items("Editorial")}=={"red car":"","red cars":"review"}
        manual=fields(dom(client.get(link)))
        assert "3 phrases / 0 exact captures" in dom(client.get(link)).text
        manual_id=create(manual).url.params["plan"]
        assert len(load_plan(history,"Editorial",manual_id)["pages"])==3
        preview=dom(client.get(link+"&dataset="+rid))
        assert "3 phrases / 2 exact captures" in preview.text and "blue bike" not in preview.text
        form=fields(preview)
        assert create(dict(form,source_list="Foreign")).status_code==400
        created=create(form)
        page=dom(created)
        assert "Copied from Cars" in page.text and "No exact capture" in page.text
        plan=created.url.params["plan"]
        pages=load_plan(history,"Editorial",plan)["pages"]
        assert sorted(p["terms"] for p in pages.values())==[["red car","red car guide"],["red cars"]]
        missing=next(k for k,p in pages.items() if p["terms"]==["red cars"])
        brief=dom(client.get("/seo/seo-content-template",params=dict(project="Editorial",plan=plan,key=missing)))
        assert brief.select_one("[name=terms]").text=="red cars"
        store.add("Editorial","Cars",[("blue bike","")])
        assert create(form).status_code==409
        assert load_plan(history,"Editorial",plan)["pages"]==pages
        assert not store.campaigns("Editorial")


def test_saved_plan_and_restore(tmp_path):
    from seo_analysis.storage.editorial import load_plan
    ws=studio_workspace(tmp_path)
    history=History(ws)
    history.add_project("Editorial")
    history.add_project("Other")
    rid=save_bundle(history,"Editorial",ObservationBundle.model_validate_json(
        (DOCS/"example-editorial.json").read_bytes()))
    with TestClient(create_studio(ws),base_url=ORIGIN,headers={"Origin":ORIGIN}) as client:
        root="/seo/keyword-strategy-builder?project=Editorial"
        def dom(response):
            assert response.status_code==200,response.text[:200]
            return BeautifulSoup(response.text,"html.parser").main
        screen=dom(client.get(root))
        token=screen.select_one("[name=token]")["value"]
        scope=screen.select_one("[name=scope] option")["value"]
        def action(op,**data):
            return client.post("/seo/content/action",data=dict(project="Editorial",token=token,op=op,**data))
        response=action("plan",dataset=rid,scope=scope,name="Vehicles")
        dom(response)
        pid=response.url.params["plan"]
        from seo_analysis.app.runner import ToolRunner
        from seo_analysis.core import tools
        from seo_analysis.research.imports import ExportInput
        from seo_analysis.ui.catalog_metrics import strategy_rows
        import csv
        from io import StringIO

        def catalog(locale):
            return ToolRunner(ws).run(tools.IMPORT,ExportInput(str(DOCS/"example-gap.csv"),
                "keywords","Strategy sample","2026-01-02",locale=locale),project="Editorial",log=lambda _:None).run_id
        run=catalog("en-IR")
        assert client.get(root+"&scope="+scope+"&metrics="+catalog("fa-IR")).status_code==400
        sample=dom(client.get(root+"&scope="+scope+"&metrics="+run))
        assert "Volume 50 / Transactional" in sample.text and "Unmeasured" in sample.text
        chosen=root+"&plan="+pid+"&metrics="+run+"&intent=Informational&min_demand=0"
        screen=dom(client.get(chosen))
        assert "Volume 0 / Informational" in screen.text and "red car" not in screen.text
        assert "Volume 0 / Informational" in dom(client.get(screen.find("a",string="Topics and pages")["href"])).text
        data=client.get(screen.find("a",string="Export filtered plan")["href"])
        row,=csv.DictReader(StringIO(data.content.decode("utf-8-sig")))
        assert row["Volume"]=="0" and row["Provider intent"]=="Informational" and row["Catalog"]==run
        assert "blue bike" not in dom(client.get(chosen.replace("demand=0","demand=1"))).text
        assert client.get(chosen.replace("demand=0","demand=-1")).status_code==400
        ambiguity=strategy_rows(["what car?"],{"what car?":[{},{}]})["what car?"]
        assert ambiguity["question"] and not ambiguity["intent"] and ambiguity["status"]=="Ambiguous"
        def pages():
            return load_plan(history,"Editorial",pid)["pages"]
        main,child=sorted(pages(),key=lambda k:-len(pages()[k]["terms"]))
        assert client.get(root.replace("Editorial","Other")+"&plan="+pid).status_code==404
        props=dict(plan=pid,key=child,parent=main,target="https://example.test/bike",tag="Guide")
        tree=dom(action("assign",base=1,**props))
        assert len(tree.select(".topic-cluster"))==1
        assert {a["href"] for a in tree.select(".topic-cluster a")}=={"#page-"+main,"#page-"+child}
        assigned=dom(client.get(tree.select_one('.strategy-choices a[href*="bucket=assigned"]')["href"]))
        assert [p["data-plan-page"] for p in assigned.select("[data-plan-page]")]==[child]
        assert "bucket=assigned" in assigned.find("a",string="Table")["href"]
        assert "bucket=assigned" in assigned.find("a",string="Export filtered plan")["href"]
        assert action("assign",base=1,**props).status_code==409
        assert action("assign",base=2,plan=pid,key=main,parent=child).status_code==400
        dom(action("merge",base=2,plan=pid,key=child,dest=main))
        assert len(pages())==1 and len(pages()[main]["terms"])==3
        dom(action("undo",base=3,plan=pid,version=2))
        assert pages()[child]["parent"]==main
        assert "example.test/bike" in client.get(root+"&plan="+pid+"&download=1&filter=Guide").text
        dom(action("move",base=4,plan=pid,key=main,pick="red car guide",dest="new"))
        assert len(pages())==3
        response=client.post("/seo/discovery/import",data=dict(project="Editorial",token=token,engine="Google",
            language="en",device="mobile",market="IR",observed="2026-01-02"),
            files={"file":("discovery.csv",(DOCS/"example-discovery.csv").read_bytes())})
        source=response.url.params["source"]
        topic=dom(client.get("/seo/topic-research",params=dict(project="Editorial",source=source,seed="car")))
        import csv
        from io import BytesIO,StringIO
        from openpyxl import load_workbook
        assert "6 distinct ideas / 3 repeats" in topic.text
        path="/seo/topic-research"
        query=dict(project="Editorial",source=source,seed="car",phrase="price",layout="Explorer")
        explorer=dom(client.get(path,params=query))
        assert len(explorer.select("tbody tr"))==2
        exported=client.get(explorer.find("a",string="Export ideas CSV")["href"])
        result=list(csv.DictReader(StringIO(exported.content.decode("utf-8-sig"))))
        assert [r["Idea"] for r in result]==["car price","car price today"]
        assert result[1]["Observed path"]=="car > car red > car price > car price today"
        workbook=client.get(explorer.find("a",string="Export topic to XLSX")["href"])
        sheet=load_workbook(BytesIO(workbook.content)).active
        assert sheet.max_row==3 and sheet["H3"].value=="car price today"
        tree=dom(client.get(path,params=query|dict(layout="Mind Map")))
        assert "car red" in tree.select_one(".topic-map").text and "jaguar" not in tree.select_one(".topic-map").text
        assert "1 distinct idea" in dom(client.get(path,params=query|dict(phrase="",surface="paa"))).text
        row=topic.select_one("[name=item]")["value"]
        saved=dom(action("favorite",source=source,item=row,seed="car",keep="1"))
        assert "Remove favorite" in saved.text
        only=dom(client.get(path,params=query|dict(layout="Favorite Ideas",phrase="")))
        assert "1 distinct idea" in only.text and "Remove favorite" in only.text
        dom(action("collect",source=source,pick=row))
        brief=dom(action("plan",name="Brief"))
        template=dom(client.get(brief.find("a",string="Build template")["href"]))
        phrase=template.textarea.text
        created=action("create",terms=phrase,target="https://example.test/car")
        assert "Brief source" in dom(created).text
        doc=created.url.params["doc"]
        for base,body in enumerate(["## Title <script>bad()</script>","**Bold**"],1):
            assert action("auto",base=base,doc=doc,title=phrase,body=body).status_code==200
        assert action("restore",doc=doc,version=2,base=2).status_code==409
        restored=action("restore",doc=doc,version=2,base=3)
        assert dom(restored).select_one("[name=base]")["value"]=="4"
        export=client.get(str(restored.url)+"&download=1&format=html").text
        assert "<script>" not in export and "&lt;script&gt;" in export and "<h2" in export
        assert "**Bold**" in dom(client.get(str(restored.url)+"&version=3")).textarea.text
        assert "Remove favorite" not in dom(action("favorite",source=source,item=row,seed="car",keep="0")).text


def test_writing_evidence():
    from seo_analysis.research.editorial import formatted, reference_terms
    refs=[dict(url="https://example.test/"+path,excerpt="guide about bicycles") for path in ("a","a","b")]
    assert dict(reference_terms(refs,["guide"]))["bicycles"]==[refs[0],refs[2]]
    assert "guide" not in dict(reference_terms(refs,["guide"]))
    assert len(checks("", "واژه "*31+"؟ "+"کوتاه",[])["passages"])==1
    assert '<strong>متن</strong>' in formatted("**متن**")


def test_page_campaign_matches():
    import pytest
    from seo_analysis.research.page_campaign import assignments, prioritize

    a,b = "https://example.test/a","https://example.test/b"
    pages = {a:dict(title="Red car"), b:dict(text="red car")}
    def setup(lines):
        return assignments("Test","example.test",lines,pages)["rows"]
    assert setup("red car\nRED CAR")==[dict(phrase="red car",url=a,reason="Title")]
    pages[b]["title"]="red car"
    assert setup("red car")[0]["url"]==b
    with pytest.raises(ValueError,match="Conflicting"):
        setup(f"red car | {a}\nRed Car | {b}")
    with pytest.raises(ValueError,match="200"):
        setup("\n".join(f"item {i}" for i in range(201)))
    groups = prioritize(setup(f"car | {a}\nbike | {b}\nboat"),lambda url,terms:
        dict(page={},ideas=[("Phrase","missing"),("High","title")]) if url==b else None)
    assert [r["priority"] for r in groups]==["High","Unassessed","Needs URL"]


def test_reference_profile_legacy_and_persian():
    from seo_analysis.research.editorial import reference_profile,reference_profiles
    page = reference_profile(dict(text="\u062e\u0648\u0628\u061f "+("word "*31),h1="Old"))
    assert page["long"]==1 and page["sentences"]==2 and page["average"]==16
    assert page["outline"] is None and page["h1"]=="Old"
    refs = [dict(url="https://example.test/ref")]*2
    result = reference_profiles(refs,{"https://example.test/ref":dict(text="One sentence.")},"https://other.test/")
    assert result["measured"]==1 and result["median_words"]==2
    assert reference_profiles(refs,{},"https://example.test/")["median_words"] is None
