"""Sherlock planning, evidence, editing and observed page checks."""
from collections import Counter
from difflib import unified_diff
from html import escape
from uuid import uuid4
from seo_analysis.storage.keyword_store import KeywordStore, keyword_key, market
from seo_analysis.storage.editorial import plans, load_plan, save_plan, favorites, favorite
from seo_analysis.research.editorial import formatted, reference_terms, reference_profiles
from hashlib import sha256
from urllib.parse import urlsplit
import json

from fastapi import HTTPException, Request
from starlette.concurrency import run_in_threadpool
from fastapi.responses import RedirectResponse, Response

from seo_analysis.core import tools
from seo_analysis.research import page_campaign as campaign, draft_overlap
from seo_analysis.core.network import HttpOrigin
from seo_analysis.core.urls import url_key
from seo_analysis.research.competitive import index, snapshot_key
from seo_analysis.research.content_plan import sampled_page_comparisons
from seo_analysis.research.editorial import checks, clusters, compare_checks, references
from seo_analysis.research.observation_bundle import BUNDLE_TOOL
from seo_analysis.research.questions import build_question_tree, question_seeds, topic_ideas
from seo_analysis.storage.editorial import documents, revision, save, versions
from seo_analysis.ui.catalog_metrics import keyword_metrics, strategy_rows
from seo_analysis.ui.audit_read import load_audit
from seo_analysis.ui.keyword_routes import table_export

STRATEGY = "keyword-strategy-builder"
TOPICS = "topic-research"
TOPIC_VIEWS = ("Cards","Explorer","Overview","Mind Map","Favorite Ideas")
TOPIC_FIELDS = ("source","seed","domain","crawl","layout","surface","phrase","ideas_page")
TEMPLATE = "seo-content-template"
WRITER = "seo-writing-assistant"
CHECKER = "on-page-seo-checker"
CONTENT = {STRATEGY:"Strategy",TOPICS:"Topics",TEMPLATE:"Template",WRITER:"Editor",CHECKER:"Page checks"}


def register_content(app,history,detail,artifact,load_bundle,form,link,render):
    def sources(project, *, crawl_only=False):
        result = {}
        for r in history.list_runs(project,archived=False):
            tool = r["tool"]
            if crawl_only and tool not in (tools.AUDIT.id,tools.CRAWL.id):
                continue
            if tool not in (tools.AUDIT.id,tools.CRAWL.id,tools.WORDPRESS.id,tools.IMPORT.id,BUNDLE_TOOL,"studio.discovery",campaign.TOOL):
                continue
            data = detail(r["id"])
            m = data["manifest"]
            if tool==tools.IMPORT.id and m["parameters"].get("kind")!="questions":
                continue
            names = {campaign.TOOL:campaign.FILE,tools.AUDIT.id:"snapshot.jsonl",tools.CRAWL.id:"snapshot.jsonl",
                     tools.WORDPRESS.id:"wordpress.json",tools.IMPORT.id:"dataset.json","studio.discovery":"discovery.json"}
            if tool in names and names[tool] not in m["artifacts"]:
                continue
            if tool==BUNDLE_TOOL and r["status"]!="succeeded":
                continue
            result[r["id"]] = r | {"data":data,"file":names.get(tool)}
        return result

    def source(items,rid,*allowed):
        if rid not in items or items[rid]["tool"] not in allowed:
            raise HTTPException(404,"Unknown project source.")
        r = items[rid]
        return artifact(r["data"],r["file"])

    def pages(items,rid):
        if not rid:
            return {}
        path = source(items,rid,tools.AUDIT.id,tools.CRAWL.id)
        output = {}
        with path.open(encoding="utf8") as f:
            for line in f:
                if not line.strip():
                    continue
                p = json.loads(line)
                if p.get("final_status")==200 and p.get("fetch_state")=="ok":
                    output[url_key(p.get("final_url") or p["url"])] = p
        return output

    def questions(items,rid):
        if not rid:
            return []
        rows = json.loads(source(items,rid,"studio.discovery",tools.IMPORT.id).read_text("utf8"))["rows"]
        return [r for r in rows if r.get("child") and r.get("parent")]

    def samples(items,project,rid):
        if not rid:
            return {}
        if rid not in items or items[rid]["tool"]!=BUNDLE_TOOL:
            raise HTTPException(404)
        groups,_ = index(load_bundle(project,rid))
        result = {}
        for scope,days in groups.items():
            for day, captures in days.items():
                label = " / ".join(map(str, (day,*scope)))
                key = snapshot_key(rid,day,scope)
                result[key] = (label,captures,dict(provider=scope[0],observed=day,
                                               locale=scope[1]+"/"+scope[2],device=scope[3]))
        return result

    def page_review(project, preview, source):
        from seo_analysis.ui.dashboard import catalog, FILE, snapshot_bytes, parse_snapshot
        from seo_analysis.research.owned import mapping
        from seo_analysis.research.owned_keywords import page_choices

        options = {k:v for k,v in catalog(history,project).items()
                   if v["native"] and v["status"]=="succeeded"}
        preview.update(options=options,source=source)
        if not source:
            return
        if source not in options:
            raise HTTPException(404,"Choose a complete Search Console snapshot in this project.")
        run = detail(source)
        raw,digest = snapshot_bytes(run,FILE,artifact)
        data = parse_snapshot(raw,run)
        prop = data["source"].get("property")
        if mapping(history.targets(project),prop,history.google_connection(project,"gsc"))!="Matches project website":
            raise HTTPException(409,"Choose a snapshot matching this website and connected property.")
        try:
            review = page_choices(data,preview["terms"])
        except (ValueError,TypeError,KeyError,OverflowError) as exc:
            raise HTTPException(409,"Choose a complete Web report with valid daily page data.") from exc
        preview.update(review=review,stamp=sha256((preview["stamp"]+source+digest).encode()).hexdigest())

    def list_preview(project, name, snapshots, scope):
        store = KeywordStore(history)
        location = next((r["market"] for r in store.lists(project) if r["name"]==name),None)
        if not location:
            raise HTTPException(404,"Unknown keyword list in this project.")
        if scope and (scope not in snapshots or snapshots[scope][2]["locale"].split("/")[0]!=location):
            raise HTTPException(400,"Choose a snapshot matching the list market.")
        try:
            terms = [m["term"] for m in store.members(project,name)]
        except ValueError as exc:
            raise HTTPException(409,"Reload the list before planning.") from exc
        if not 1<=len(terms)<=500:
            raise HTTPException(400,"Plan a list with 1 to 500 phrases. Copy a smaller selection into a new list if needed.")
        captures = snapshots[scope][1] if scope else {}
        matched = {q:captures[q] for q in terms if q in captures}
        groups = [g["queries"] for g in clusters(matched)]
        groups.extend([q] for q in terms if q not in matched)
        stamp = sha256(json.dumps([project,name,location,terms,scope, matched and [c.id for c in matched.values()]]).encode()).hexdigest()
        return dict(name=name,market=location,stamp=stamp,terms=terms,groups=groups,total=len(terms),matched=matched)

    def evidence(items,project,f):
        rid = f.get("dataset","")
        scopes = samples(items,project,rid)
        scope = f.get("scope","")
        if scope not in scopes and (scope or rid):
            raise HTTPException(400,"Choose a comparable snapshot.")
        label, captures, context = scopes.get(scope,("Manual brief",{},{}))
        terms = list(dict.fromkeys(t.strip() for t in f.get("terms","").splitlines() if t.strip()))
        if not terms or len(terms)>50 or any(len(t)>512 for t in terms):
            raise HTTPException(400,"Supply 1-50 phrases, up to 512 characters each.")
        target = f.get("target","").strip()
        try:
            HttpOrigin.from_url(target)
        except ValueError as exc:
            raise HTTPException(400,str(exc)) from exc
        crawl = f.get("crawl","")
        snapshot = pages(items,crawl)
        refs = references(captures,terms,snapshot,target)
        profiles = reference_profiles(refs,snapshot,target)
        brief = [b for b in history.brief_sources(project) if b["query"] in terms]
        rankings = {q:[dict(url=r.url,rank=r.rank) for r in captures[q].results
                       if r.kind=="organic" and url_key(r.url)==url_key(target)] for q in terms if q in captures}
        origin = None
        if f.get("from_plan"):
            plan = load_plan(history,project,f["from_plan"],f.get("from_version",""))
            entry = plan["pages"].get(f.get("from_page"))
            if not entry or plan["dataset"]!=rid or plan["scope"]!=scope:
                raise HTTPException(400,"Plan and evidence do not match.")
            origin = dict(plan=plan["plan"],version=plan["version"],name=plan["name"],key=f["from_page"],
                          edited=terms!=entry["terms"] or target!=entry["target"])
        return target,dict(profiles=profiles,origin=origin,terms=terms,context=context,rankings=rankings,dataset=rid,scope=scope,label=label,crawl=crawl,
                           crawl_date=items[crawl]["started"] if crawl else "",refs=refs,brief=brief,
                           captures={q:captures[q].id for q in terms if q in captures})

    def observed(items,rid,target,terms,cache=None):
        if cache is None:
            cache = {}
        if "pages" not in cache:
            cache["pages"] = pages(items,rid)
        p = cache["pages"].get(url_key(target))
        if not p:
            return None
        r = items[rid]
        rules = []
        m = r["data"]["manifest"]
        if "findings.json" in m["artifacts"]:
            if "audit" not in cache:
                artifact(r["data"],"findings.json")
                cache["audit"] = load_audit(r["data"]["directory"],m)
            row = cache["audit"].evidence.get(p.get("evidence_id"))
            if row:
                rules = row.rules
        result = checks(p.get("title",""),p.get("text",""),terms)
        ideas = [("High" if rule in ("seo.noindex","seo.canonical","seo.missing-title") else "Audit",rule)
                 for rule in sorted(rules)]
        ideas.sort(key=lambda i:i[0]!="High")
        ideas += [("Review",idea) for idea in result["ideas"] if not idea.startswith("Check whether these topics")]
        ideas += [("Phrase",f"Review coverage of {term}") for term in terms if term not in result["covered"]]
        return dict(checks=result,ideas=ideas,page=p,run=r,audited="findings.json" in m["artifacts"])

    @app.post("/seo/content/action")
    async def action(request: Request):
        f = await form(request,repeated=("pick","term"),max_bytes=2000000)
        project,op = f.get("project"),f.get("op")
        if not project or project not in {p["name"] for p in history.projects()}:
            raise HTTPException(404)
        doc = f.get("doc","")
        if op=="list-brief":
            picked = set(f.get("term",[]))
            try:
                members = {m["term"]:m for m in KeywordStore(history).members(project,f.get("list",""))}
            except ValueError as exc:
                raise HTTPException(404,"Unknown keyword list.") from exc
            if not 1<=len(picked)<=50 or not picked.issubset(members):
                raise HTTPException(400,"Select 1 to 50 current phrases from this list.")
            for q in sorted(picked):
                member = members[q]
                history.collect_brief_item(project,q,source_run=member["source_run"] or "",
                                           row_ref=member["source_ref"] or "")
            return RedirectResponse(link(TOPICS,project=project)+"#project-brief",303)
        if op=="campaign":
            from seo_analysis.ui.seo_reports import publish
            crawl = f.get("crawl","")
            try:
                setup = campaign.assignments(f.get("name",""),f.get("domain",""),f.get("assignments",""),
                                             pages(sources(project),crawl))
            except ValueError as exc:
                raise HTTPException(400,str(exc)) from None
            setup.update(crawl=crawl)
            identity = sha256(json.dumps([campaign.TOOL,project,setup],sort_keys=True).encode()).hexdigest()
            rid = await run_in_threadpool(publish,history,project,identity,campaign.TOOL,campaign.FILE,
                setup,{"name":setup["name"]},{"phrases":len(setup["rows"])})
            return RedirectResponse(link(CHECKER,project=project,campaign=rid,crawl=crawl),303)
        if op=="restore":
            old = revision(history,project,doc,f.get("version",""))
            save(history,project,old["title"],old["body"],old["target"],old["evidence"],doc,f.get("base"))
            return RedirectResponse(link(WRITER,project=project,doc=doc),303)
        if op=="favorite":
            rid = f.get("source","")
            item = f.get("item","")
            row = next((r for r in questions(sources(project),rid) if str(r["row"])==item),None)
            if not row:
                raise HTTPException(404)
            favorite(history,project,rid,item,row["child"],f.get("keep")=="1")
            return RedirectResponse(link(TOPICS,project=project,**{k:f.get(k) for k in TOPIC_FIELDS}),303)
        if op=="plan":
            rid = f.get("dataset","")
            scope = f.get("scope","")
            list_name = f.get("source_list","")
            if list_name:
                snapshots = samples(sources(project),project,rid) if rid else {}
                if bool(rid)!=bool(scope):
                    raise HTTPException(400,"Choose a snapshot or use list only.")
                preview = list_preview(project,list_name,snapshots,scope)
                await run_in_threadpool(page_review,project,preview,f.get("gsc",""))
                if preview["stamp"]!=f.get("stamp"):
                    raise HTTPException(409,"List membership changed. Check the source too. Preview it again before saving.")
                groups = preview["groups"]
                reuse: dict[str,list[str]] = {}
                if preview["source"]:
                    remaining = {}
                    singles = []
                    for i,q in enumerate(preview["terms"]):
                        choice = f.get(f"url{i}","")
                        if choice:
                            options = preview["review"]["pages"][q]
                            if choice not in {str(j) for j in range(len(options))}:
                                raise HTTPException(400,"Choose an observed page for this keyword.")
                            reuse.setdefault(options[int(choice)]["url"],[]).append(q)
                        elif q in preview["matched"]:
                            remaining[q] = preview["matched"][q]
                        else:
                            singles.append([q])
                    groups = [g["queries"] for g in clusters(remaining)] + singles
                    if any(len(qs)>50 for qs in reuse.values()):
                        raise HTTPException(400,"Choose at most 50 keywords per existing page.")
            elif rid:
                snapshots = samples(sources(project),project,rid)
                if scope not in snapshots:
                    raise HTTPException(400,"Choose a valid snapshot.")
                groups = [g["queries"] for g in clusters(snapshots[scope][1])]
            else:
                scope = ""
                groups = [[b["query"]] for b in history.brief_items(project)[:50]]
            entries = {uuid4().hex:dict(terms=g[i:i+50],parent="",target="",tag="")
                       for g in groups for i in range(0,len(g),50)}
            if list_name:
                for url,qs in reuse.items():
                    entries[uuid4().hex] = dict(terms=qs,parent="",target=url,tag="")
                for entry in entries.values():
                    if preview["source"]:
                        entry.update(review_source=preview["source"],review_start=preview["review"]["start"],
                                     review_end=preview["review"]["end"])
                    entry.update(source_list=list_name,list_market=preview["market"])
            pid = save_plan(history,project,f.get("name",""),rid,scope,entries)
            return RedirectResponse(link(STRATEGY,project=project,plan=pid,layout="map"),303)
        if op in ("assign","move","merge","undo"):
            pid = f.get("plan","")
            plan = load_plan(history,project,pid,f.get("version","") if op=="undo" else "")
            entries = plan["pages"]
            key = f.get("key","")
            if op!="undo" and key not in entries:
                raise HTTPException(404)
            if op=="assign":
                target = f.get("target","").strip()
                if target:
                    try:
                        HttpOrigin.from_url(target)
                    except ValueError as exc:
                        raise HTTPException(400,str(exc)) from exc
                entries[key].update(target=target,parent=f.get("parent",""),tag=f.get("tag","").strip())
            elif op in ("move","merge"):
                dest = f.get("dest","")
                if dest=="new" and op=="move":
                    dest=uuid4().hex
                    entries[dest]=dict(entries[key],terms=[],target="",tag="",parent="",
                                       source_list=entries[key].get("source_list",""),
                                       list_market=entries[key].get("list_market",""))
                if dest not in entries or dest==key:
                    raise HTTPException(400,"Choose a different destination.")
                original = entries[key]["terms"]
                moved = original[:] if op=="merge" else [q for q in original if q in f.get("pick",[])]
                if not moved:
                    raise HTTPException(400,"Select phrases to move.")
                entries[dest]["terms"].extend(moved)
                entries[key]["terms"]=[q for q in original if q not in moved]
                if not entries[key]["terms"]:
                    if entries[dest]["parent"]==key:
                        entries[dest]["parent"]=""
                    for page in entries.values():
                        if page["parent"]==key:
                            page["parent"]=entries[dest]["parent"] or dest
                    del entries[key]
            save_plan(history,project,plan["name"],plan["dataset"],plan["scope"],entries,pid,f.get("base"))
            return RedirectResponse(link(STRATEGY,project=project,plan=pid,layout="map"),303)
        body = f.get("body","").replace("\r\n","\n").replace("\r","\n")
        if "\x00" in body:
            raise HTTPException(400,"Import plain text only.")
        if op in ("save","auto"):
            current = revision(history,project,doc)
            doc,v = save(history,project,f.get("title",""),body,current["target"],
                         current["evidence"],doc,f.get("base"))
            if op=="auto":
                return {"version":v,"preview":formatted(body),"checks":checks(f.get("title",""),body,current["evidence"]["terms"])}
        else:
            items = sources(project)
            if op=="collect":
                rid = f.get("source","")
                rows = questions(items,rid)
                selected = [r for r in rows if str(r["row"]) in f.get("pick",[])]
                if not 1<=len(selected)<=200:
                    raise HTTPException(400,"Select up to 200 observed phrases.")
                for r in selected:
                    history.collect_brief_item(project,r["child"],source_run=rid,row_ref=str(r["row"]))
                return RedirectResponse(link(TOPICS,project=project,**{k:f.get(k) for k in TOPIC_FIELDS}),303)
            if op=="task":
                current = revision(history,project,doc)
                rid = f.get("crawl")
                result = observed(items,rid,current["target"],current["evidence"]["terms"])
                idea = f.get("idea")
                if not result or idea not in [i[1] for i in result["ideas"]]:
                    raise HTTPException(400,"Select an observed recommendation.")
                rule = "editorial."+doc+"."+sha256(idea.encode()).hexdigest()[:20]
                history.save_task(project,rule,current["target"],action=idea,title=current["title"],
                                  baseline_run=rid,criterion="Recheck the target after a fresh crawl.")
                return RedirectResponse(link(CHECKER,project=project,doc=doc,crawl=rid),303)
            if op not in ("create","import"):
                raise HTTPException(400)
            target, ev = evidence(items,project,f)
            doc,v = save(history,project,ev["terms"][0][:500],body if op=="import" else "",target,ev)
        return RedirectResponse(link(WRITER,project=project,doc=doc),303)

    def view(request,ctx,runs):
        args, project, report = request.query_params,ctx["project"],ctx["report"]
        def show(**extra):
            return render("seo_report",**(ctx | dict(content_reports=CONTENT) | extra))
        if not project:
            return show()
        items = {} if report==WRITER and not args.get("doc") else sources(project,crawl_only=report==WRITER)
        docs = documents(history,project)
        brief = history.brief_items(project)
        doc = args.get("doc","")
        crawls = [r for r in items.values() if r["tool"] in (tools.AUDIT.id,tools.CRAWL.id)]
        crawl = args.get("crawl","")
        ctx.update(docs=docs,brief=brief,doc=doc,crawls=crawls,crawl=crawl)
        if report==TOPICS:
            options = [r for r in items.values() if r["tool"] in ("studio.discovery",tools.IMPORT.id)]
            rid = args.get("source",options[0]["id"] if options else "")
            requested = args.get("seed","").strip()
            domain = args.get("domain","").strip()
            def params(r):
                return r["data"]["manifest"]["parameters"]
            def topics(rows):
                if any(r.get("seed") for r in rows):
                    return question_seeds(rows)
                return sorted({r["parent"] for r in rows})
            def match(seeds):
                # Never merge separate branches with the same normalized spelling.
                if requested in seeds:
                    return requested
                hits = [s for s in seeds if keyword_key(s)==keyword_key(requested)]
                return hits[0] if len(hits)==1 else requested
            title_hits = []
            checked = 0
            try:
                location = market(args.get("market","IR"))
                if domain:
                    if any(c in domain for c in "/?#:@") or any(c.isspace() for c in domain):
                        raise ValueError("Enter a hostname without a path or port.")
                    host = HttpOrigin.from_url("https://"+domain).host
                    crawl = crawl or (crawls[0]["id"] if crawls else "")
                    for url, page in pages(items,crawl).items():
                        hostname = urlsplit(url).hostname
                        if hostname==host or hostname.endswith("."+host):
                            checked += 1
                            title = page.get("title") or ""
                            phrase = keyword_key(requested)
                            if phrase and " "+phrase+" " in " "+keyword_key(title)+" ":
                                title_hits.append((url,title))
            except ValueError as exc:
                raise HTTPException(400,str(exc)) from exc
            if args.get("lookup"):
                rid = ""
                candidates = sorted(options,key=lambda r:(params(r).get("observed") or "",r["started"]),reverse=True)
                for candidate in candidates:
                    if (params(candidate).get("market") or "").upper()!=location:
                        continue
                    names = topics(questions(items,candidate["id"]))
                    if match(names) in names:
                        rid = candidate["id"]
                        break
            rows = questions(items,rid)
            seeds = topics(rows)
            seed = match(seeds) if requested else (seeds[0] if seeds else "")
            if rid:
                location = params(items[rid]).get("market") or ""
            ctx.update(location=location,domain=domain,crawl=crawl,checked=checked,
                       title_hits=title_hits,crawl_date=items[crawl]["started"][:10] if domain and crawl else "")
            tree = build_question_tree(rows,seed) if seed in seeds else None
            layout = args.get("layout","Cards")
            surface = args.get("surface","")
            surfaces = sorted({r.get("surface") or "question" for r in rows})
            if surface and surface not in surfaces:
                raise HTTPException(400,"Choose a search feature from this source.")
            phrase = args.get("phrase","").strip()
            if layout not in TOPIC_VIEWS or len(phrase)>512:
                raise HTTPException(400,"Choose a topic view and a shorter filter.")
            saved = favorites(history,project,rid)
            ideas, repeated = topic_ideas(rows,seed,surface=surface,phrase=phrase,saved=saved,
                                          favorites_only=layout=="Favorite Ideas") if tree else ([],0)
            meta = params(items[rid]) if rid else {}
            dataset = meta.get("dataset","")
            headlines = []
            if dataset in items and items[dataset]["tool"]==BUNDLE_TOOL:
                for capture in load_bundle(project,dataset).captures:
                    if (capture.engine.casefold()==meta.get("engine","").casefold() and capture.query==seed
                            and capture.observed_at.date().isoformat()==meta.get("observed")
                            and capture.effective_market==location and capture.device==meta.get("device")
                            and capture.language.casefold()==meta.get("language","").casefold()):
                        headlines.extend((capture.id,r) for r in capture.results if r.kind=="organic" and r.title)
            if args.get("download") and rid:
                return table_export("topic-ideas",
                    ["Source","Seed","Market","Observed","Provider","Surface","Parent","Idea","Depth",
                     "Row","Favorite","Observed path"],
                    ([rid,seed,location,meta.get("observed"),meta.get("provider") or meta.get("engine"),
                      r["surface"],r["parent"],r["child"],r["depth"],r["row"],str(r["row"]) in saved,
                      " > ".join(r["path"])] for r in ideas),args.get("format","csv"))
            last = max(1,(len(ideas)+49)//50)
            try:
                page = max(1,min(last,int(args.get("ideas_page","1"))))
            except ValueError:
                raise HTTPException(400,"Unknown topic page.") from None
            state = dict(project=project,source=rid,seed=seed,domain=domain,crawl=crawl,
                         layout=layout,phrase=phrase,surface=surface,ideas_page=page)
            def idea_href(**changes):
                return link(TOPICS,**(state|changes))
            cards = ideas[(page-1)*50:page*50]
            branches = {}
            for r in cards:
                branch = branches
                for name in r["path"]:
                    branch = branch.setdefault(name,{})
            return show(options=options,source=rid,seeds=seeds,seed=seed,tree=tree,
                        cards=cards,topic_state=state,idea_href=idea_href,idea_pages=last,
                        layouts=TOPIC_VIEWS,idea_total=len(ideas),repeated=repeated,
                        surfaces=surfaces,
                        surface_counts=Counter(r["surface"] for r in ideas),
                        level_counts=sorted(Counter(r["depth"] for r in ideas).items()),
                        branches=branches,headlines=headlines,headline_dataset=dataset,topic_meta=meta,
                        favorites=saved)
        if report in (STRATEGY,TEMPLATE):
            plan = load_plan(history,project,args["plan"]) if args.get("plan") else None
            list_name = args.get("source_list","") if report==STRATEGY and not plan else ""
            if list_name:
                rid = args.get("dataset","")
                scopes = samples(items,project,rid)
                preview = list_preview(project,list_name,scopes,"")
                eligible = {k:v for k,v in scopes.items() if v[2]["locale"].split("/")[0]==preview["market"]}
                scope = args.get("scope") or next(iter(eligible),"")
                if scope:
                    preview = list_preview(project,list_name,scopes,scope)
                page_review(project,preview,args.get("gsc",""))
                return show(list_preview=preview,scopes=eligible,plans=plans(history,project),
                            state=dict(project=project,dataset=rid,scope=scope))
            rid = plan["dataset"] if plan else args.get("dataset",ctx["datasets"][0]["id"] if ctx["datasets"] and report==STRATEGY else "")
            scopes = samples(items,project,rid)
            scope = plan["scope"] if plan else args.get("scope") or next(iter(scopes),"")
            if scope and scope not in scopes:
                raise HTTPException(404)
            label,captures,snapshot = scopes.get(scope,("",{},{}))
            groups = clusters(captures) if (report==STRATEGY and not plan) or args.get("group") else []
            state = dict(project=project,dataset=rid,scope=scope)
            if report==STRATEGY:
                options, grouped = {}, {}
                if snapshot:
                    market_code, language = snapshot["locale"].split("/")
                    params = args if plan and args.get("metrics") else {"metrics":args.get("metrics")}
                    options, grouped = keyword_metrics(params,runs,detail,artifact,
                        snapshot["observed"],(snapshot["provider"],market_code,language),state)
                elif args.get("metrics"):
                    raise HTTPException(400,"Choose a comparable snapshot first.")
                phrases = [q for p in plan["pages"].values() for q in p["terms"]] if plan else list(captures)
                measures = strategy_rows(phrases,grouped)
                headings = ["Catalog","Match","Catalog phrase","Volume","Provider intent","Question pattern"]
                def values(q):
                    m = measures[q]
                    return [state.get("metrics",""),m["status"],m["source"],m["volume"],m["intent"],m["question"]]
                ctx.update(plans=plans(history,project),plan=plan,measures=measures,catalog_options=options,
                           snapshot=snapshot)
                if plan:
                    entries = plan["pages"]
                    ctx.update(list_origin=next(iter(entries.values())).get("source_list",""))
                    query = args.get("filter","").strip().casefold()
                    ordered = []
                    for key,page in entries.items():
                        if not page["parent"]:
                            ordered.append((key,page))
                            ordered.extend((k,p) for k,p in entries.items() if p["parent"]==key)
                    visible = [(k,p) for k,p in ordered if query in " ".join(
                        [p["tag"],p["target"],*p["terms"]]).casefold()]
                    intent = state.get("intent","").casefold()
                    minimum = state.get("min_demand","")
                    def qualifies(q):
                        m = measures[q]
                        return ((not intent or m["intent"].casefold()==intent)
                                and (not minimum or m["volume"] is not None and m["volume"]>=int(minimum)))
                    visible = [(k,p) for k,p in visible if any(qualifies(q) for q in p["terms"])]
                    buckets = {
                        "": ("All Pages",visible),
                        "assigned": ("Assigned URLs",[(k,p) for k,p in visible if p["target"]]),
                        "unassigned": ("Unassigned",[(k,p) for k,p in visible if not p["target"]]),
                        "questions": ("Questions",[(k,p) for k,p in visible if any(measures[q]["question"] for q in p["terms"])]),
                    }
                    bucket = args.get("bucket","")
                    if bucket not in buckets:
                        raise HTTPException(400,"Unknown page filter.")
                    visible = buckets[bucket][1]
                    filters = {k:state[k] for k in ("metrics","intent","min_demand") if k in state}
                    ctx.update(metric_filters=dict(filters,bucket=bucket),filters=filters,bucket=bucket,
                               buckets={k:(title,len(rows)) for k,(title,rows) in buckets.items()},
                               intent_choices=sorted({m["intent"] for m in measures.values() if m["intent"]}))
                    if args.get("download"):
                        return table_export("saved-plan",["Plan","Version","Scope","Page","Parent","Target","Tag","Phrase","Capture","Source list","List market",*headings],
                            ([plan["name"],plan["version"],scopes[scope][0] if scope else "List only" if p.get("source_list") else "Project brief",
                              k,p["parent"],p["target"],p["tag"],q,captures[q].id if q in captures else "",p.get("source_list",""),p.get("list_market",""),*values(q)]
                             for k,p in visible for q in p["terms"]))
                    try:
                        offset=max(0,int(args.get("offset","0")))
                    except ValueError:
                        raise HTTPException(400,"Invalid plan offset.") from None
                    if offset>=len(visible):
                        offset = 0
                    topics = {}
                    for key, page in visible:
                        root = page["parent"] or key
                        topics.setdefault(root,dict(title=entries[root]["terms"][0],pages=[],count=0))
                        topics[root]["pages"].append((key,page))
                        topics[root]["count"] += len(page["terms"])
                    ctx.update(topics=topics,keyword_count=sum(t["count"] for t in topics.values()),
                               origin_page=next(iter(entries.values())))
                    ctx.update(visible_pages=visible[offset:offset+25],plan_filter=args.get("filter",""),
                               offset=offset,total_pages=len(visible))
                assignments = {}
                for d in docs:
                    ev = revision(history,project,d["document"])["evidence"]
                    if ev["scope"]==scope and ev["dataset"]==rid:
                        assignments.setdefault(tuple(sorted(ev["terms"])),[]).append(d)
                if args.get("download"):
                    return table_export("strategy",["Corpus","Scope","Group","Query","Capture","Assigned pages",*headings],
                        ([rid,label,i,q,captures[q].id," | ".join(d["target"] for d in assignments.get(tuple(g["queries"]),[])),*values(q)]
                         for i,g in enumerate(groups,1) for q in g["queries"]))
                return show(as_tuple=tuple,state=state,scopes=scopes,groups=groups,assignments=assignments,
                            map_view=args.get("layout")=="map",captures=captures)
            terms = args.get("terms","")
            if args.get("source_page") and not plan:
                source_page = args["source_page"]
                matches_page = sorted((min(r.rank for r in c.results if r.kind=="organic"
                                           and url_key(r.url)==source_page),q)
                                      for q,c in captures.items() if any(r.kind=="organic"
                                      and url_key(r.url)==source_page for r in c.results))
                if not matches_page:
                    raise HTTPException(404,"No ranking evidence for this page in the snapshot.")
                terms = "\n".join(q for _,q in matches_page[:50])
                ctx.update(source_page=source_page,source_count=len(matches_page))
            if args.get("group"):
                try:
                    group = int(args["group"])
                    if not 1<=group<=len(groups):
                        raise ValueError
                except ValueError:
                    raise HTTPException(404) from None
                terms = "\n".join(groups[group-1]["queries"])
            wp = []
            for r in items.values():
                if r["tool"]==tools.WORDPRESS.id:
                    data = json.loads(source(items,r["id"],tools.WORDPRESS.id).read_text("utf8"))
                    wp.extend((p["url"],p.get("title"),data["observed_at"]) for p in data["items"] if p.get("url"))
            target = args.get("target","")
            if plan:
                page=plan["pages"].get(args.get("key",""))
                if not page:
                    raise HTTPException(404)
                terms="\n".join(page["terms"])
                target=page["target"]
                state.update(from_plan=plan["plan"],from_page=args["key"],from_version=plan["version"])
            elif args.get("from_plan"):
                state.update({k:args.get(k,"") for k in ("from_plan","from_page","from_version")})
            ev = None
            if args.get("preview"):
                target,ev = evidence(items,project,args)
            if ev and args.get("download"):
                if args.get("format")=="docx":
                    from seo_analysis.reporting.content_brief import build_brief
                    return Response(build_brief(target,ev,reference_terms(ev["refs"],ev["terms"])),
                        media_type="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
                        headers={"Content-Disposition":'attachment; filename="content-brief.docx"'})
                return table_export("content-brief",["Target","Scope","Query","Capture","Rank","Reference","Date","Reference text","Crawl","Evidence"],
                    ([target,ev["label"],q,ev["captures"].get(q),r.get("rank"),r.get("url"),r.get("date"),
                      r.get("excerpt"),ev["crawl"],r.get("evidence")] for q in ev["terms"]
                     for r in [row for row in ev["refs"] if row["term"]==q] or [{}]))
            return show(state=state,scopes=scopes,terms=terms,wp=wp,target=target,ev=ev,
                        suggestions=reference_terms(ev["refs"],ev["terms"]) if ev else [])
        if report==CHECKER and not doc:
            campaigns = [r for r in items.values() if r["tool"]==campaign.TOOL]
            chosen = args.get("campaign","")
            if not chosen:
                targets = history.targets(project)
                return show(campaigns=campaigns,default_domain=urlsplit(targets[0]["url"]).hostname if targets else "")
            setup = json.loads(source(items,chosen,campaign.TOOL).read_text("utf8"))
            crawl = args.get("crawl",setup["crawl"] if setup["crawl"] in items else "")
            if crawl=="none":
                crawl = ""
            if crawl:
                source(items,crawl,tools.CRAWL.id,tools.AUDIT.id)
            cache = {}
            queue = campaign.prioritize(setup["rows"],lambda url,terms:
                observed(items,crawl,url,terms,cache) if crawl else None)
            priority = args.get("priority","All")
            order = args.get("order","priority")
            if priority not in ("All",*campaign.PRIORITIES) or order not in ("priority","ideas","url"):
                raise HTTPException(400,"Unknown campaign filter.")
            if order=="ideas":
                queue.sort(key=lambda r:-len(r["ideas"]))
            if order=="url":
                queue.sort(key=lambda r:r["url"])
            visible = [r for r in queue if priority in ("All",r["priority"])]
            if args.get("download"):
                return table_export("page-checks",["Campaign","Setup crawl","Review crawl","Page","Evidence",
                                    "Priority","Idea count","Phrase","Assignment","Suggestions"],
                    ([chosen,setup["crawl"],crawl,r["url"],r["evidence"],r["priority"],
                      len(r["ideas"]) if r["priority"] not in ("Unassessed","Needs URL") else None,
                      item["phrase"],item["reason"]," / ".join(item.get("candidates",[]))]
                     for r in visible for item in r["rows"]))
            return show(campaigns=campaigns,setup=setup,chosen=chosen,crawl=crawl,queue=visible,
                        priorities=campaign.PRIORITIES,order=order,priority=priority,
                        campaign_counts=Counter(r["priority"] for r in queue))
        if not doc:
            return show()
        current = revision(history,project,doc,args.get("version",""))
        ev = current["evidence"]
        ctx.update(current=current,ev=ev,suggestions=reference_terms(ev["refs"],ev["terms"]))
        if report==WRITER:
            corpus = args.get("corpus","")
            if corpus:
                path = source(items,corpus,tools.AUDIT.id,tools.CRAWL.id)
                overlap = draft_overlap.review(current["body"],current["target"],path)
                if args.get("match_csv"):
                    return table_export("draft-matches",["Document","Revision","Target","Crawl","Source URL","Evidence",
                        "Matching windows","Draft example","Source example","Compared pages","Distinct draft windows"],
                        ([doc,current["version"],current["target"],corpus,r["url"],r["evidence"],r["count"],
                          r["draft"],r["source"],overlap["eligible"],overlap["total"]] for r in overlap["rows"]))
                ctx.update(overlap=overlap,corpus=corpus,corpus_run=items[corpus],
                           audit_source=items[corpus]["tool"]==tools.AUDIT.id)
            if args.get("download") and args.get("format")=="html":
                title = escape(current["title"])
                language = args.get("language","")
                if language not in ("","fa","en"):
                    raise HTTPException(400,"Unknown export language.")
                content = ('<!doctype html><html dir="auto" lang="'+language+'"><head><meta charset="utf-8">'
                    '<meta name="viewport" content="width=device-width, initial-scale=1"><title>'+title+'</title></head>'
                    '<main style="max-width:48rem;margin:4rem auto;font:18px/1.7 system-ui">'
                    '<h1 dir="auto">'+title+'</h1>'+formatted(current["body"])+'</main></html>')
                return Response(content,media_type="text/html",
                    headers={"Content-Disposition":"attachment; filename=draft.html"})
            if args.get("download"):
                return Response(current["title"]+"\n\n"+current["body"],media_type="text/plain",
                                headers={"Content-Disposition":"attachment; filename=draft.txt"})
            saved = versions(history,project,doc)
            before = args.get("before",str(current["version"]-1) if current["version"]>1 else "")
            previous = revision(history,project,doc,before) if before else None
            score = checks(current["title"],current["body"],ev["terms"])
            diff,delta = "",None
            if previous:
                def lines(r):
                    return [r["title"],*r["body"].splitlines()]
                diff = "\n".join(unified_diff(lines(previous),lines(current),lineterm=""))
                delta = compare_checks(checks(previous["title"],previous["body"],ev["terms"]),score)
            return show(saved=saved,score=score,diff=diff,delta=delta,before=before,
                        preview_html=formatted(current["body"]))
        baseline = args.get("baseline","")
        now = observed(items,crawl,current["target"],ev["terms"]) if crawl else None
        old = observed(items,baseline,current["target"],ev["terms"]) if baseline else None
        if crawl and baseline and items[baseline]["started"]>=items[crawl]["started"]:
            raise HTTPException(400,"Choose an earlier baseline.")
        changes = []
        if old and now:
            for priority,idea in sorted(set(old["ideas"]) | set(now["ideas"])):
                if priority in ("High","Audit") and not (old["audited"] and now["audited"]):
                    status = "Unassessed"
                elif (priority,idea) not in old["ideas"]:
                    status = "New"
                elif (priority,idea) not in now["ideas"]:
                    status = "No longer flagged"
                else:
                    status = "Persistent"
                changes.append((idea,status))
        comparison = []
        if now and ev.get("rankings") and ev.get("context"):
            groups = []
            competitors = {}
            for q,results in ev["rankings"].items():
                refs = [r for r in ev["refs"] if r["term"]==q and r["words"] is not None
                        and urlsplit(r["url"]).hostname!=urlsplit(current["target"]).hostname]
                for r in refs:
                    competitors[url_key(r["url"])] = dict(url=r["url"],words=r["words"])
                groups.append(dict(query=q,observations=[dict(kind="serp",rank=r["rank"],url=r["url"],
                    evidence=dict(run_id=ev["dataset"],capture=ev["captures"][q])) for r in results+refs]))
            comparison = sampled_page_comparisons(groups,{ev["dataset"]:ev["context"]},
                {url_key(current["target"]):dict(words=now["checks"]["words"])},competitors)
        tasks = [t for t in history.tasks(project) if t["rule"].startswith("editorial."+doc+".") and t["page_key"]==current["target"]]
        if args.get("priority","All") not in ("High","Audit","Review","Phrase","All"):
            raise HTTPException(400,"Unknown idea group.")
        return show(now=now,old=old,baseline=baseline,selected_priority=args.get("priority","All"),tasks=tasks,changes=changes,comparison=comparison,
                    delta=compare_checks(old["checks"],now["checks"]) if old and now else None)
    return view
