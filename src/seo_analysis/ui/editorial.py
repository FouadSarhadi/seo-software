"""Studio planning, evidence, editing and observed page checks."""
from difflib import unified_diff
from hashlib import sha256
from urllib.parse import urlsplit
import json

from fastapi import HTTPException, Request
from fastapi.responses import RedirectResponse, Response

from seo_analysis.core import tools
from seo_analysis.core.network import HttpOrigin
from seo_analysis.core.urls import url_key
from seo_analysis.research.competitive import index
from seo_analysis.research.content_plan import sampled_page_comparisons
from seo_analysis.research.editorial import checks, clusters, compare_checks, references
from seo_analysis.research.observation_bundle import BUNDLE_TOOL
from seo_analysis.research.questions import build_question_tree, question_seeds
from seo_analysis.storage.editorial import documents, revision, save, versions
from seo_analysis.ui.audit_read import load_audit
from seo_analysis.ui.keyword_routes import table_export

STRATEGY = "keyword-strategy-builder"
TOPICS = "topic-research"
TEMPLATE = "seo-content-template"
WRITER = "seo-writing-assistant"
CHECKER = "on-page-seo-checker"
CONTENT = {STRATEGY:"Strategy",TOPICS:"Topics",TEMPLATE:"Template",WRITER:"Editor",CHECKER:"Page checks"}


def register_content(app,history,detail,artifact,load_bundle,form,link,render):
    def sources(project):
        result = {}
        for r in history.list_runs(project,archived=False):
            tool = r["tool"]
            if tool not in (tools.AUDIT.id,tools.CRAWL.id,tools.WORDPRESS.id,tools.IMPORT.id,BUNDLE_TOOL,"studio.discovery"):
                continue
            data = detail(r["id"])
            m = data["manifest"]
            if tool==tools.IMPORT.id and m["parameters"].get("kind")!="questions":
                continue
            names = {tools.AUDIT.id:"snapshot.jsonl",tools.CRAWL.id:"snapshot.jsonl",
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
                key = sha256(json.dumps([rid,day,scope]).encode()).hexdigest()[:20]
                result[key] = (label,captures,dict(provider=scope[0],observed=day,
                                               locale=scope[1]+"/"+scope[2],device=scope[3]))
        return result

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
        refs = references(captures,terms,pages(items,crawl),target)
        brief = [b for b in history.brief_sources(project) if b["query"] in terms]
        rankings = {q:[dict(url=r.url,rank=r.rank) for r in captures[q].results
                       if r.kind=="organic" and url_key(r.url)==url_key(target)] for q in terms if q in captures}
        return target,dict(terms=terms,context=context,rankings=rankings,dataset=rid,scope=scope,label=label,crawl=crawl,
                           crawl_date=items[crawl]["started"] if crawl else "",refs=refs,brief=brief,
                           captures={q:captures[q].id for q in terms if q in captures})

    def observed(items,rid,target,terms):
        p = pages(items,rid).get(url_key(target))
        if not p:
            return None
        r = items[rid]
        rules = []
        m = r["data"]["manifest"]
        if "findings.json" in m["artifacts"]:
            artifact(r["data"],"findings.json")
            audit = load_audit(r["data"]["directory"],m)
            row = audit.evidence.get(p.get("evidence_id"))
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
        f = await form(request,repeated=("pick",),max_bytes=2000000)
        project,op = f.get("project"),f.get("op")
        if not project or project not in {p["name"] for p in history.projects()}:
            raise HTTPException(404)
        doc = f.get("doc","")
        if op in ("save","auto"):
            current = revision(history,project,doc)
            doc,v = save(history,project,f.get("title",""),f.get("body",""),current["target"],
                         current["evidence"],doc,f.get("base"))
            if op=="auto":
                return {"version":v,"checks":checks(f.get("title",""),f.get("body",""),current["evidence"]["terms"])}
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
                return RedirectResponse(link(TOPICS,project=project,source=rid,seed=f.get("seed")),303)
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
            if op!="create":
                raise HTTPException(400)
            target, ev = evidence(items,project,f)
            doc,v = save(history,project,ev["terms"][0],"",target,ev)
        return RedirectResponse(link(WRITER,project=project,doc=doc),303)

    def view(request,ctx,runs):
        args, project, report = request.query_params,ctx["project"],ctx["report"]
        def show(**extra):
            return render("seo_report",**(ctx | dict(content_reports=CONTENT) | extra))
        if not project:
            return show()
        items = {} if report==WRITER else sources(project)
        docs = documents(history,project)
        brief = history.brief_items(project)
        doc = args.get("doc","")
        crawls = [r for r in items.values() if r["tool"] in (tools.AUDIT.id,tools.CRAWL.id)]
        crawl = args.get("crawl","")
        ctx.update(docs=docs,brief=brief,doc=doc,crawls=crawls,crawl=crawl)
        if report==TOPICS:
            options = [r for r in items.values() if r["tool"] in ("studio.discovery",tools.IMPORT.id)]
            rid = args.get("source",options[0]["id"] if options else "")
            rows = questions(items,rid)
            seeds = sorted({r["parent"] for r in rows}|set(question_seeds(rows)))
            seed = args.get("seed") or (seeds[0] if seeds else "")
            tree = build_question_tree(rows,seed) if seed in seeds else None
            return show(options=options,source=rid,seeds=seeds,seed=seed,tree=tree)
        if report in (STRATEGY,TEMPLATE):
            rid = args.get("dataset",ctx["datasets"][0]["id"] if ctx["datasets"] and report==STRATEGY else "")
            scopes = samples(items,project,rid)
            scope = args.get("scope") or next(iter(scopes),"")
            if scope and scope not in scopes:
                raise HTTPException(404)
            _,captures,_ = scopes.get(scope,("",{},{}))
            groups = clusters(captures) if report==STRATEGY or args.get("group") else []
            state = dict(project=project,dataset=rid,scope=scope)
            if report==STRATEGY:
                assignments = {}
                for d in docs:
                    ev = revision(history,project,d["document"])["evidence"]
                    if ev["scope"]==scope and ev["dataset"]==rid:
                        assignments.setdefault(tuple(sorted(ev["terms"])),[]).append(d)
                if args.get("download"):
                    return table_export("strategy",["Corpus","Scope","Group","Query","Capture","Assigned pages"],
                        ([rid,label,i,q,captures[q].id," | ".join(d["target"] for d in assignments.get(tuple(g["queries"]),[]))]
                         for i,g in enumerate(groups,1) for q in g["queries"]))
                return show(as_tuple=tuple,state=state,scopes=scopes,groups=groups,assignments=assignments,
                            map_view=args.get("layout")=="map",captures=captures)
            terms = args.get("terms","")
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
            ev = None
            if args.get("preview"):
                target,ev = evidence(items,project,args)
            return show(state=state,scopes=scopes,terms=terms,wp=wp,target=target,ev=ev)
        if not doc:
            return show()
        current = revision(history,project,doc,args.get("version",""))
        ev = current["evidence"]
        ctx.update(current=current,ev=ev)
        if report==WRITER:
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
            return show(saved=saved,score=score,diff=diff,delta=delta,before=before)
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
        return show(now=now,old=old,baseline=baseline,tasks=tasks,changes=changes,comparison=comparison,
                    delta=compare_checks(old["checks"],now["checks"]) if old and now else None)
    return view
