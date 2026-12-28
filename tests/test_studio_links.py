import csv
from io import StringIO
from pathlib import Path

from bs4 import BeautifulSoup
from fastapi.testclient import TestClient

from seo_analysis.research.links import compare, edges, normalize, site
from seo_analysis.storage.history import History
from seo_analysis.ui.links import REPORTS,TABS
from seo_analysis.ui.studio import create_studio, studio_workspace
from seo_analysis.web.extract import capture_markup

SAMPLE = (Path(__file__).parents[1]/"docs/seo-workspace/example-links.csv").read_bytes()
ORIGIN = "http://127.0.0.1:8766"


def test_attributes_and_direction():
    soup = BeautifulSoup('<main><a href="https://other.test/">A</a>'
                         '<a rel="nofollow" href="https://other.test/">B</a></main>',"html.parser")
    result = capture_markup(soup,"https://mine.test/")
    assert len(result["links"])==1
    rows, skipped = normalize([dict(r,source_url="https://mine.test/",row=i)
                               for i,r in enumerate(result["link_details"])])
    assert not skipped and len(edges(rows))==1 and not edges(rows,"best")
    assert [r["follow"] for r in rows]==["yes","no"]
    assert compare(rows,["mine.test"])[0]["mine.test"] == set()
    assert site("a.b.alpha.co.ir")=="alpha.co.ir"


def test_studio_links(tmp_path):
    ws=studio_workspace(tmp_path)
    history=History(ws)
    history.add_project("Site",website="https://example.test")
    history.add_project("Other")
    with TestClient(create_studio(ws),base_url=ORIGIN,headers={"Origin":ORIGIN}) as c:
        def doc(response):
            assert response.status_code==200,response.text[:500]
            return BeautifulSoup(response.text,"html.parser").main

        root="/seo/backlinks?project=Site"
        token=doc(c.get(root)).select_one("input[name=token]")["value"]
        common=dict(token=token,project="Site",target="example.test",rivals="rival.test")

        def upload(day, sample=SAMPLE):
            response=c.post("/seo/links/import",data=dict(common,observed=day,provider="Test",report="backlinks"),
                            files={"file":("test.csv",sample)})
            doc(response)
            return response.url.params["source"]

        rid=upload("2026-01-01")
        overview = doc(c.get("/seo/dashboard?project=Site"))
        card = overview.select_one(".dash-metrics a[href*='backlinks']")
        assert rid in card["href"]
        assert rid not in doc(c.get("/seo/dashboard?project=Other")).text
        params=dict(project="Site",source=rid,target="example.test",rivals="rival.test")
        for slug in REPORTS:
            doc(c.get("/seo/"+slug,params=params))
        for panel in TABS:
            doc(c.get("/seo/backlinks",params=dict(params,panel=panel)))
        def export(panel):
            response=c.get("/seo/backlinks",params=dict(params,panel=panel,download=1))
            return list(csv.DictReader(StringIO(response.content.decode("utf-8-sig"))))
        overview=doc(c.get(root,params=dict(params,panel="Overview")))
        kinds=overview.select_one('[data-chart="Backlink types and attributes"]')
        assert kinds.select_one('[data-measure="Link type"] b').text=="3"
        for option in kinds.select('[data-measure="Follow status"] a'):
            response=c.get(option["href"]+"&download=1")
            records=list(csv.DictReader(StringIO(response.content.decode("utf-8-sig"))))
            assert len({(r["From"],r["To"]) for r in records})==int(option.b.text)==2
        filtered=doc(c.get(root,params=dict(params,panel="Overview",q="Guide")))
        assert filtered.select_one('[data-measure="Link type"] b').text=="1"
        assert filtered.select_one('[data-measure="Observed pairs"] b').text=="3"
        all_rows=export("All")
        assert len(all_rows)==4
        assert int(card.b.text)==len({r["Domain"] for r in all_rows})
        pairs = {(r["From"],r["To"]) for r in all_rows}
        assert f"{len(pairs)} backlink pairs" in card.text
        assert len({(r["From"],r["To"]) for r in all_rows})==3
        assert {r["Domain"] for r in all_rows}=={"alpha.co.ir","beta.test"}
        assert [r["Anchor"] for r in export("Best")]==["More"]
        best=doc(c.get("/seo/backlinks",params=dict(params,panel="Best")))
        assert "1 of 4 filtered evidence rows kept for 1 pair." in best.text
        decisions=c.get(best.find("a",string="Export row decisions CSV")["href"])
        review=list(csv.DictReader(StringIO(decisions.content.decode("utf-8-sig"))))
        assert [r["Anchor"] for r in review if r["Result"]=="Included"]==["More"]
        assert "Another pair" in next(r["Reasons"] for r in review if r["Anchor"]=="Guide")
        assert "Follow failed" in next(r["Reasons"] for r in review if r["Anchor"]=="Details")
        def batch(value):
            return c.post("/seo/links/targets",data=dict(token=token,project="Site",source=rid,mode="auto"),
                          files={"file":("targets.txt",value.encode())})
        sample="example.test\nhttps://example.test/a\nprefix https://example.test/b\nhttps://user:secret@example.test/\nunknown.test\nwww.example.test"
        receipt=batch(sample)
        report=doc(receipt)
        assert "Analyzed targets (6)" in report.text and "secret" not in report.text
        assert batch(sample).url==receipt.url
        assert c.get(str(receipt.url).replace("Site","Other")).status_code==404
        exported=c.get(str(receipt.url)+"&download=1&bulk_sort=pairs")
        compare=list(csv.DictReader(StringIO(exported.content.decode("utf-8-sig"))))
        assert [r["Backlinks"] for r in compare]==["3","2","1","","",""]
        assert compare[0]["Follow"]=="2" and compare[0]["Non-follow"]=="2"
        assert [r["Result"] for r in compare[3:]]==["Invalid domain or URL","No evidence","Duplicate of line 1"]
        assert "secret" not in exported.text
        assert "Analyzed targets (200)" in doc(batch("example.test\n"*200)).text
        assert batch("example.test\n"*201).status_code==400
        assert [r["Anchor"] for r in export("Outbound")]==["Resource"]
        gap=doc(c.get("/seo/backlink-gap",params=params))
        assert {row.select_one("td").text:row.select("td")[3].text for row in gap.select("tbody tr")}=={
            "alpha.co.ir":"Shared","beta.test":"Unique","gamma.test":"Prospect"}
        assert c.get("/seo/backlinks",params=dict(params,project="Other")).status_code==404

        def decide(source, decision):
            return c.post("/seo/links/review",data=dict(common,source=source,domain="gamma.test",
                          kind="prospect",decision=decision,note="Reviewed"))
        doc(decide(rid,"Shortlisted"))
        newer=upload("2026-01-02")
        doc(decide(newer,"Shortlisted"))
        doc(decide(newer,"Contacted"))
        task,=history.tasks("Site")
        assert task["progress"]=="Contacted" and len(history.task_events(task["id"]))==2
        assert not history.tasks("Other")
        audit = dict(common,source=newer,domain="beta.test",kind="audit",decision="Investigate")
        doc(c.post("/seo/links/review",data=audit))
        assert c.post("/seo/links/review",data=dict(audit,domain="gamma.test")).status_code==404
        assert history.task("Site","links.audit.example.test","beta.test")["progress"]=="Investigate"
        both=doc(c.get(root+"&source="+newer+"&history=1"))
        assert "First observed 2026-01-01" in both.text and "Last observed 2026-01-02" in both.text
        short=upload("2026-01-03",(Path(__file__).parents[1]/"docs/seo-workspace/example-links-partial.csv").read_bytes())
        missing=doc(c.get("/seo/link-building",params=dict(params,source=short)))
        assert "Previously reviewed" in missing.text and "gamma.test" in missing.text
        assert "Contacted" in missing.select_one('select[name=decision] option[selected]').text

        changed=upload("2026-01-04",Path("docs/seo-workspace/w5-links.csv").read_bytes())
        def filtered(**args):
            response=c.get("/seo/backlinks",params=dict(project="Site",target="example.test",
                source=changed,baseline=rid,download=1)|args)
            assert response.status_code==200
            return list(csv.DictReader(StringIO(response.content.decode("utf-8-sig"))))
        page = dict(link_scope="url",target="https://example.test/b")
        match = doc(c.get("/seo/backlinks",params=dict(page,project="Site",lookup=1)))
        assert match.select_one("select[name=source] option[selected]")["value"]==newer
        assert "Inbound pairs" in match.text
        saved = match.select_one("[data-applied]")["data-applied"]
        assert newer in saved and "link_scope=url" in saved and "lookup=" not in saved
        assert [row["Anchor"] for row in csv.DictReader(StringIO(c.get(saved+"&download=1").content.decode("utf-8-sig")))]==["More"]
        assert [r["Anchor"] for r in filtered(**page,source=newer)]==["More"]
        assert not filtered(**page,source=newer,panel="Outbound")
        assert not filtered(**page)
        assert len(filtered(link_scope="prefix",target="https://example.test/",source=newer))==4
        assert len(filtered(link_scope="prefix",target="https://example.test/a",source=newer))==3
        assert not filtered(link_scope="prefix",target="https://example.test/a/",source=newer)
        assert not filtered(link_scope="prefix",target="http://example.test/",source=newer)
        assert not filtered(link_scope="url",target="https://example.test/a?tag=x",source=newer)
        assert all(r["Analyzed target"]==page["target"] and r["Target scope"]=="url"
                   for r in filtered(**page,source=newer))
        assert c.post("/seo/links/review",data=audit|page).status_code==404
        assert "No saved samples" in doc(c.get("/seo/backlinks",params=dict(page,project="Other",lookup=1))).text
        for invalid in ("example.test/a","https://example.test/a#frag"):
            assert "full HTTP" in doc(c.get(root+"&link_scope=url",params=dict(project="Site",target=invalid,link_scope="url"))).text
        assert not filtered(source=short,change="Reported lost")
        assert [r["Domain"] for r in filtered(change="Reported lost")]==["beta.test"]
        assert [r["Domain"] for r in filtered(change="First in sample")]==["new.test"]
        assert [r["Domain"] for r in filtered(status="Active",follow="yes",placement="content",
            change="Still active",mobile="yes",link_type="text")]==["alpha.co.ir"]
        assert c.get(root+"&source="+rid+"&baseline="+changed).status_code==400
        chart=doc(c.get(root+"&source="+changed+"&panel=Network&status=Active"))
        assert len(chart.select("svg g"))==5
        assert len(chart.select("svg path[marker-end]"))==len(filtered(panel="Network",status="Active"))==4
        assert "Third" in doc(c.get(next(a["href"] for a in chart.select("table a") if "third.test" in a.text))).text
        network_args=dict(panel="Network",status="Active",source=changed,project="Site",target="example.test")
        one=doc(c.get("/seo/backlinks",params=dict(network_args,depth=1,node="new.test")))
        assert len(one.select("svg g"))==3
        assert "Outside map" in one.text
        def audit_graph(page):
            section=page.select_one("#network-accounting")
            counts={r.th.text:int(r.td.text) for r in section.select("tr")}
            export=c.get(section.a["href"])
            records=list(csv.DictReader(StringIO(export.content.decode("utf-8-sig"))))
            assert len(records)==7 and sum(counts.values())==7
            assert counts["Displayed"]==len(page.select("svg path[marker-end]"))
            assert [r["Referring domain"] for r in records if r["Passes filters"]=="No"]==["beta.test"]
            return counts
        assert audit_graph(one)=={"Displayed":2,"Filtered out":1,"Beyond depth":2,
                                  "Outside incoming network":2,"Domain limit":0}
        assert audit_graph(chart)["Beyond depth"]==0
        expanded=doc(c.get(one.find("a",string="Expand new.test")["href"]))
        assert len(expanded.select("svg g"))==2
        assert audit_graph(expanded)["Beyond depth"]==1
        assert "second.test" in expanded.select_one("section[aria-label='Domain details']").text
        subset=filtered(panel="Network",status="Active",depth=1,center="new.test")
        assert [(r["Domain"],r["Graph center"]) for r in subset]==[("second.test","new.test")]
        assert len(filtered(panel="Network",status="Active",depth=1,center="rival.test"))==2
        assert len(filtered(panel="Network",status="Active",depth=1))==2
        assert c.get("/seo/backlinks",params=dict(network_args,depth=4)).status_code==400
        assert c.get("/seo/backlinks",params=dict(network_args,limit=9999)).status_code==400
        form=doc(c.get(root+"&source="+changed+"&ref=beta.test")).select_one("form[action*=review]")
        fields={e["name"]:e.get("value","") for e in form.select("input[name]")}
        fields["decision"]="Keep"
        doc(c.post("/seo/links/review",data=fields))
        assert filtered(change="Reported lost")[0]["Pair decision"]=="Keep"
        assert "Keep |" in doc(c.get(root+"&source="+changed+"&ref=beta.test")).text
        overview=doc(c.get(root+"&source="+changed+"&panel=Overview&baseline="+rid))
        assert "Reported lost 1" in overview.text and "Still active 1" in overview.text
        assert "Confirmed active pairs" in overview.text
        ledger=overview.select_one("#link-reconciliation")
        accounting={r.td.text:[int(v.text) for v in r.find_all("td")[1:]]
                    for r in ledger.select("table[aria-label='Inbound row accounting'] tbody tr")}
        assert accounting["Input rows"]==[8,7]
        assert accounting["Internal links"]==[1,0]
        assert accounting["Repeated pairs"]==[1,0]
        assert accounting["Outside target scope"]==[3,4]
        assert accounting["Distinct inbound pairs"]==[3,3]
        assert accounting["Active domains"]==[2,2]
        evidence=c.get(ledger.find("a",string="Export all paired evidence")["href"])
        pairs=list(csv.DictReader(StringIO(evidence.content.decode("utf-8-sig"))))
        assert len(pairs)==4
        absent,=[p for p in pairs if p["Pair change"]=="Absent from sample"]
        assert absent["Current rows"]=="" and absent["Domain change"]=="Still active"
        assert {p["Referring domain"] for p in pairs if p["Domain change"]=="Reported lost"}=={"beta.test"}
        domains=doc(c.get("/seo/referring-domains",params=dict(params,source=changed,baseline=rid)))
        assert domains.select_one("#link-reconciliation").text==ledger.text
        table=overview.select_one("table[aria-label='Inbound history']")
        assert len(table.select("tbody tr"))==4
        series_url=overview.find("a",string="Export history CSV")["href"]
        series=list(csv.DictReader(StringIO(c.get(series_url).content.decode("utf-8-sig"))))
        assert [r["Run"] for r in series]==[changed,short,newer,rid]
        assert series[1]["Absent from sample"]=="2" and series[1]["Reported lost"]=="0"
        assert series[0]["Baseline run"]==short and series[0]["Reported lost"]=="0"
        assert series[-1]["Baseline run"]==series[-1]["First in sample"]==""
        assert "new.test" in doc(c.get(table.select_one("a[href*='change=First']")["href"])).text
        assert c.get(root+"&panel=Overview&window=-1").status_code==400
        exact=doc(c.get("/seo/backlink-audit",params=dict(page,project="Site",source=newer,audit_tab="Overview")))
        assert exact.select_one("table[aria-label='Inbound history'] tbody tr td:nth-child(2)").text=="1"
        assert len(doc(c.get(root+"&source="+changed+"&panel=Bulk",params={
            "project":"Site","panel":"Bulk","source":changed,"rivals":"\n".join(
                "site"+str(i)+".test" for i in range(49))})).select(".tiles article"))==50
        assert history.task("Site","links.audit.example.test","beta.test")["progress"]=="Investigate"
        assert c.post("/seo/links/review",data=fields|{"domain":"gamma.test"}).status_code==404
        assert "No source coverage" in doc(c.get("/seo/backlink-gap",params=dict(params,
            rivals="unseen.test"))).text


        settings=dict(common,source=rid,name="Monthly",mode="latest",link_scope="domain",window="3m")
        def save(**changes):
            return c.post("/seo/links/campaign",data=settings|changes,follow_redirects=False)
        created=save()
        assert created.status_code==303
        entry=created.headers["location"]
        assert save().headers["location"]==entry
        assert save(window="2m").status_code==400
        assert save(project="Other").status_code==404
        assert save(link_scope="url").status_code==400
        assert c.get(entry.replace("Site","Other")).status_code==404
        launch=c.get(entry)
        assert launch.url.params["source"]==changed and launch.url.params["window"]=="3m"
        assert doc(launch).select_one('nav[aria-label="History window"] [aria-current]').text=="Last 3 months"
        assert c.get(save(**page).headers["location"]).url.params["source"]==newer
        fixed=save(mode="fixed").headers["location"]
        assert c.get(fixed).url.params["source"]==rid
        history.set_archived(rid,True)
        assert "fixed sample is unavailable" in doc(c.get(fixed)).text
        history.set_archived(rid,False)
        assert "No successful sample" in doc(c.get(save(target="absent.test").headers["location"])).text
        for provider in ("Second","Third"):
            doc(c.post("/seo/links/import",data=dict(common,observed="2026-01-01",provider=provider,report="backlinks"),
                       files={"file":("test.csv",SAMPLE)}))
        about=doc(c.get("/seo/backlink-audit",params=dict(project="Site",source=rid,target="example.test",audit_tab="About")))
        assert "3 distinct inbound URL pairs. 3 appear in multiple runs and 3 appear under" in about.text
        assert len(list(csv.DictReader(StringIO(c.get(series_url).content.decode("utf-8-sig")))))==4

        # A manual decision and observed inbound evidence are independent.
        def monitor_rows(run,baseline="",**filters):
            page=doc(c.get("/seo/link-building",params=dict(params,source=run,baseline=baseline,**filters)))
            panel=page.select_one("#prospect-monitor")
            if not panel.find("table"):
                return []
            assert c.get(panel.find("a",string="Inspect links")["href"]).status_code==200
            response=c.get(panel.find("a",string="Export prospect checks")["href"])
            return list(csv.DictReader(StringIO(response.content.decode("utf-8-sig"))))
        absent,=monitor_rows(short,rid)
        assert absent["Change"]=="Absent from both" and absent["Decision"]=="Contacted"
        acquired=upload("2026-01-05",SAMPLE.replace(b"rival.test/home",b"example.test/home"))
        active,=monitor_rows(acquired,rid,stage="Contacted")
        assert active["Change"]=="First in sample" and active["Check"]=="Check active link"
        assert not monitor_rows(acquired,rid,stage="Acquired")
        doc(decide(acquired,"Acquired"))
        assert monitor_rows(acquired)[0]["Check"]==""
        lost=upload("2026-01-06",SAMPLE.replace(b"rival.test/home",b"example.test/home").replace(
            b"Reference,,yes,text,content,yes,active",b"Reference,,yes,text,content,yes,lost"))
        recheck,=monitor_rows(lost,acquired)
        assert recheck["Change"]=="Reported lost" and recheck["Check"]=="Review acquisition"
        assert recheck["Decision"]=="Acquired" and recheck["Original run"]==rid
        assert history.task("Site","links.prospect.example.test","gamma.test")["progress"]=="Acquired"
        assert not history.tasks("Other")


def test_campaign_history_excludes_partial_and_parallel_runs():
    from seo_analysis.ui.links import campaign_series
    sources={key:dict(provider="QA",day=day,imported=True,status="succeeded",retrieved=key)
             for key,day in zip("abcdefg","1122334")}
    sources["d"]["status"]="partial"
    sources["e"]["provider"]="Other"
    sources["f"]["imported"]=False
    runs=campaign_series(sources,"g",lambda key:[],0)
    assert [(r["key"],r["baseline"]) for r in runs]==[("g","c"),("c","b"),("b",""),("a","")]
    assert campaign_series(sources,"d",lambda key:[],0)==[]
    assert campaign_series(sources,"g",lambda key:[],2)[-1]["baseline"]==""


    for key,day in zip("abcg",["2025-10-31","2025-11-01","2025-12-31","2026-01-01"]):
        sources[key]["day"]=day
    assert [r["key"] for r in campaign_series(sources,"g",lambda key:[],"3m")]==["g","c","b"]
    assert len(campaign_series(sources,"g",lambda key:[],"12m"))==4


def test_graph_keeps_pair_evidence_beyond_display_cap():
    from seo_analysis.research.links import network_slice
    rows=[dict(ref=str(i),dest="root",src=str(i),dst="root") for i in range(40)]
    rows.extend([rows[-1],dict(rows[-1],dst="root/other")])
    subset, graph=network_slice(rows,"root",None,None,1,18)
    from seo_analysis.research.links import network_accounting
    reasons,counts,_=network_accounting(rows,rows,graph)
    assert counts=={"Displayed":17,"Domain limit":23}
    assert reasons["39","root"]=="Displayed"
    assert graph["truncated"] and len(graph["nodes"])==18
    assert graph["incoming"][0]==("39",2)
    assert len(graph["incoming"])==40 and len(subset)==19
    expanded, graph=network_slice(rows,"root","absent",None,1,72)
    assert graph["missing_focus"] and not graph["truncated"] and expanded==rows


def test_w5_cycles_conflicts_and_limits():
    from seo_analysis.research.links import upstream, pair_status, transition
    rows=[dict(ref=a,dest=b,src=a,dst=b,status="active") for a,b in
          [("a","root"),("b","a"),("root","b"),("extra","root")]]
    selected,nodes,cut=upstream(rows,"root")
    assert len(selected)==4 and len(nodes)==4 and not cut
    assert upstream(rows,"root",limit=2)[2]
    assert pair_status(rows+[dict(rows[0],status="lost")])["a","root"]=="Conflict"
    assert transition("Active","Conflict")=="Uncertain"
    assert transition("Inactive","Active")=="Reactivated"


def test_partial_domain_loss_needs_every_active_pair():
    from collections import Counter
    from seo_analysis.research.links import inbound_ledger
    from seo_analysis.ui.links import compatible

    old=[dict(src=k,dst="d",dest="d",ref="a",row=i,status="active") for i,k in enumerate("xy")]
    new=[dict(r,status="lost") for r in old]
    for sample,label in [([], "Absent from sample"),(new[:1],"Uncertain"),(new,"Reported lost"),
                         ([*new,old[0]],"Uncertain"),([new[0],old[1]],"Still active")]:
        result=inbound_ledger(old,sample,"d",Counter(raw=2),Counter(raw=len(sample)))
        assert result["domains"][0]["change"]==label
    crawl=dict(imported=False,provider="crawl",crawl_scope=("site",1))
    assert not compatible(crawl,dict(crawl,crawl_scope=("site",2)))
