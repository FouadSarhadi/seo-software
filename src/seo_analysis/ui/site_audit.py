"""Sherlock Site Audit routes over project-scoped crawl evidence."""
from collections import Counter
from functools import partial
from hashlib import sha256
from pathlib import Path
from urllib.parse import quote
from seo_analysis.research import render_comparison as dom
import json

from fastapi import HTTPException, Request
from fastapi.responses import RedirectResponse
from starlette.concurrency import run_in_threadpool

from seo_analysis.app.runner import ToolRunner
from seo_analysis.connectors.performance import CruxInput, PageSpeedInput
from seo_analysis.connectors.search_console import InspectionInput
from seo_analysis.core import tools
from seo_analysis.core.network import HttpOrigin
from seo_analysis.ui.audit_read import load_audit
from seo_analysis.ui import audit_studio as sa
from seo_analysis.research.audit_analysis import analyze
from seo_analysis.research.audit_duplicates import duplicate_groups, overlap_population, usable
from seo_analysis.research.performance_history import performance_history
from seo_analysis.research.audit_schema import CATEGORIES, observation, recheck_schema
from seo_analysis.research.audit_links import links, recheck
from seo_analysis.ui.keyword_routes import table_export
from seo_analysis.ui.audit_workspace import audit_scope, audit_workspace, saved_audit
from seo_analysis.ui.seo_reports import report_url, publish
from seo_analysis.web.crawl import CrawlConfig


def issue_priority(row):
    """Order checks by access, indexability and presentation, then by reach."""
    rule = row["rule"]
    if rule.startswith("crawl."):
        return (0, "Check access", "Confirm the server response and crawl permissions before editing content.")
    if rule.startswith(("seo.noindex", "seo.canonical", "seo.redirect")):
        return (1, "Check indexing", "Confirm whether this page should appear in search and which URL should rank.")
    if rule == "seo.missing-title":
        return (2, "Add a title", "Give each affected page a distinct title describing its main subject.")
    return (3, "Review page", row.get("detail") or "Review the affected pages before making changes.")


def changes(before, after):
    old, new = ({p.url: p for p in audit.pages} for audit in (before, after))
    comparable = overlap_population(before)
    same_population = old.keys()==new.keys() and comparable==overlap_population(after)
    for url in sorted(old.keys() | new.keys()):
        a, b = old.get(url), new.get(url)
        for rule in sorted(set(a.rules if a else []) | set(b.rules if b else [])):
            if a and b and rule in a.rules and rule in b.rules:
                state = "Persistent"
            elif not a or not b:
                state = "Unassessed"
            else:
                other = b if rule in a.rules else a
                usable = other.status == 200 and not any(r.startswith("crawl.") for r in other.rules)
                if (not usable or (other.redirect_to and rule != "seo.redirect")
                        or (rule == "content.overlap" and (not same_population or url not in comparable))
                        or other.fetch_state == "ok_truncated"):
                    state = "Unassessed"
                else:
                    state = "Fixed" if rule in a.rules else "New"
            yield url, rule, state


def register_audits(app, history, render, detail, artifact, form, labels):
    enqueue, jobs, lock = app.state.audit_queue
    runner = ToolRunner(history.workspace)

    def link(project="", **params):
        return report_url("site-audit", project=project, **params)

    def runs(project):
        return [r for r in history.list_runs(project, archived=False) if r["tool"] == tools.AUDIT.id]

    def read(items, rid):
        if not rid or not any(r["id"] == rid for r in items):
            raise HTTPException(404, "Unknown project audit.")
        data = detail(rid)
        for name in ("snapshot.jsonl", "findings.json"):
            artifact(data, name)
        return load_audit(data["directory"], data["manifest"])

    def find(audit, url):
        page = next((p for p in audit.pages if p.url == url), None)
        if not page:
            raise HTTPException(404, "URL outside this audit.")
        return page

    @app.post("/seo/site-audit/rendered")
    async def rendered(request: Request):
        data = await form(request,max_bytes=200000)
        project,rid,url = (data.get(k,"") for k in ("project","audit","url"))
        if not project:
            raise HTTPException(404)
        page = find(read(runs(project),rid),url)
        try:
            capture = dom.parse_capture(data.get("capture",""),page)
        except (ValueError,OverflowError) as exc:
            raise HTTPException(400,str(exc)) from exc
        identity = sha256(json.dumps([dom.TOOL,project,rid,url,capture],sort_keys=True).encode()).hexdigest()
        run = await run_in_threadpool(publish,history,project,identity,dom.TOOL,dom.FILE,capture,
                                      dict(audit=rid,url=url,observed=capture["observed"]),{})
        return RedirectResponse(link(project,audit=rid,url=url,rendered=run)+"#rendered",303)

    @app.post("/seo/site-audit/action")
    async def action(request: Request):
        f = await form(request, max_bytes=32000)
        project, op = f.get("project"), f.get("op")
        if not project or project not in {p["name"] for p in history.projects()}:
            raise HTTPException(404)
        rid, url, rule = f.get("audit"), f.get("url"), f.get("rule")
        if op in sa.ACTIONS:
            current=read(runs(project),rid)
            data=analyze(current,sa.evidence(detail(rid),artifact))
            return sa.decision(history,project,rid,data,f)
        if op == "verify-fix":
            previous = read(runs(project), rid)
            if rule not in find(previous, url).rules:
                raise HTTPException(400, "Choose a finding from this page.")
            settings = detail(rid)["manifest"]["parameters"]
            source, kind, follow = audit_scope({"parameters": settings})
            limit, depth = settings.get("limit"), settings.get("max_depth")
            if (kind not in ("website","sitemap") or not source or not isinstance(limit,int)
                    or not 1 <= limit <= 2**63 - 1 or not isinstance(depth,int) or not 0 <= depth <= 10):
                raise HTTPException(400, "Choose a bounded website or sitemap crawl.")
            if settings.get("allow_local") and f.get("local") != "on":
                raise HTTPException(400, "Confirm local access again to verify this crawl.")
            priority = settings.get("priority_source", "")
            seeds = ()
            if priority and settings.get("seed_file") == "seeds.json":
                seeds = tuple(json.loads(artifact(detail(rid), "seeds.json").read_text("utf8")))
            cfg = CrawlConfig.for_audit(source, "", source=source, kind=kind, limit=limit, max_depth=depth,
                              seeds=seeds, priority_source=priority,
                              expand=settings.get("expand",False),render_limit=settings.get("render_limit",0),
                              link_crawl=bool(follow), allow_local=bool(settings.get("allow_local")),
                              check_guide=bool(settings.get("check_guide")))
            jid = enqueue(partial(runner.run, tools.AUDIT, cfg, project=project), project, cfg)
            return RedirectResponse(link(project,job=jid,base=rid,check_url=url,check_rule=rule),303)
        if op in ("practice-scan","practice-fix") and getattr(app.state,"practice",False):
            if project != "Practice - example.test":
                raise HTTPException(404)
            if op == "practice-fix":
                previous = read(runs(project), rid)
                if "seo.missing-title" not in find(previous, app.state.practice_site+"cars").rules:
                    raise HTTPException(400,"Run the sample audit before applying a fix.")
            app.state.title_fixed = op == "practice-fix"
            url = app.state.practice_site
            cfg = CrawlConfig.for_audit(url, "", source=url, kind="website", limit=10, max_depth=1,
                              link_crawl=True, allow_local=True,check_guide=True)
            jid = enqueue(partial(runner.run, tools.AUDIT, cfg, project=project), project, cfg)
            if op == "practice-fix":
                return RedirectResponse(link(project,job=jid,base=rid,check_url=url+"cars",
                                             check_rule="seo.missing-title"),303)
            return RedirectResponse(link(project, job=jid), 303)
        if op == "start":
            try:
                HttpOrigin.from_url(url or "")
                limit, depth = int(f.get("limit", "")), int(f.get("depth", ""))
                if not 1 <= limit <= 2**63 - 1 or not 0 <= depth <= 10:
                    raise ValueError("Enter a positive whole number of pages and depth 0-10.")
            except ValueError as exc:
                raise HTTPException(400, str(exc)) from exc
            kind = f.get("kind","website")
            if kind not in ("website","sitemap"):
                raise HTTPException(400)
            expand=f.get("expand")=="on"
            render_limit=f.get("render_limit","0")
            if render_limit not in ("0","1","3","5"):
                raise HTTPException(400,"Choose a browser sample of 0, 1, 3 or 5 pages.")
            traffic = {}
            if (expand or (kind == "website" and f.get("links"))) and f.get("prioritize") == "on":
                traffic = await run_in_threadpool(sa.site_clicks,history,project,detail,artifact,None)
            seeds = sa.priority_pages(traffic, url, max(500, limit))
            cfg = CrawlConfig.for_audit(url, "", source=url, kind=kind, limit=limit, max_depth=depth,
                              expand=expand,render_limit=int(render_limit),
                              seeds=seeds,priority_source=traffic["source"] if seeds else "",
                              link_crawl=bool(f.get("links")), allow_local=f.get("local") == "on",
                              check_guide=f.get("guide")=="on")
            jid = enqueue(partial(runner.run, tools.AUDIT, cfg, project=project), project, cfg)
            return RedirectResponse(link(project, job=jid), 303)
        if op == "cancel":
            jid = f.get("job")
            with lock:
                if jid not in jobs or jobs[jid].project != project:
                    raise HTTPException(404)
                jobs[jid].cancel.set()
                if jobs[jid].status == "queued":
                    jobs[jid].status = "cancelled"
            return RedirectResponse(link(project, job=jid), 303)
        page = find(read(runs(project), rid), url)
        if op == "review":
            if rule not in page.rules or f.get("status") not in ("open", "reviewed", "ignored"):
                raise HTTPException(400, "Choose an observed issue and review decision.")
            history.save_finding_review(project, rule, url, status=f["status"], note=f.get("note","")[:500],
                                        fingerprint=page.fingerprint, evidence_id=page.evidence_id, run_id=rid)
        elif op in ("inspect", "speed", "field"):
            spec, params = {"inspect": (tools.URL_INSPECTION, InspectionInput(url)),
                            "speed": (tools.PAGESPEED, PageSpeedInput(url)),
                            "field": (tools.CRUX, CruxInput(url, form_factor="PHONE"))}[op]
            await run_in_threadpool(runner.run, spec, params, project=project, log=lambda _: None)
        else:
            raise HTTPException(400)
        return RedirectResponse(link(project, audit=rid, url=url, rule=rule), 303)

    def observations(project, url):
        reports = {tools.URL_INSPECTION.id: "inspection.json", tools.PAGESPEED.id: "performance.json",
                   tools.CRUX.id: "performance.json", tools.LIGHTHOUSE.id: "performance.json",
                   tools.LOCAL_LIGHTHOUSE.id: "performance.json"}
        for r in history.list_runs(project, archived=False):
            if r["tool"] not in reports:
                continue
            data = detail(r["id"])
            manifest = data["manifest"]
            params = manifest["parameters"]
            target = params.get("url") or params.get("target")
            if target != url and r["tool"] not in (tools.LIGHTHOUSE.id, tools.LOCAL_LIGHTHOUSE.id):
                continue
            name = reports[r["tool"]]
            payload = json.loads(artifact(data, name).read_text("utf8")) if name in manifest["artifacts"] else {}
            if r["tool"] in (tools.LIGHTHOUSE.id, tools.LOCAL_LIGHTHOUSE.id) and payload.get("requested_url") != url:
                continue
            if r["tool"] == tools.CRUX.id and params.get("scope") != "url":
                continue
            if r["tool"]==tools.URL_INSPECTION.id:
                reports.pop(r["tool"])
            yield r, payload, manifest.get("warnings", [])
            if not reports:
                break

    def view(request, project):
        args = request.query_params
        rid, jid = args.get("audit"), args.get("job")
        ctx = dict(report="site-audit", project=project, title="Site Audit", selected={"name": project},
                   audit_link=link, labels=labels)
        with lock:
            active = {j.project: (key,j) for key,j in jobs.items() if j.status in ("queued","running")}
            job = jobs.get(jid) if project else None
        if jid and (not job or job.project != project):
            raise HTTPException(404)
        if job and job.run_id:
            followup = {}
            if args.get("base") and args.get("check_url") and args.get("check_rule"):
                followup = dict(section="compare",base=args["base"],check_url=args["check_url"],
                                check_rule=args["check_rule"])
            return RedirectResponse(link(project, audit=job.run_id, **followup), 303)
        if not (rid or jid or args.get("setup")):
            cards = []
            order = args.get("order","project")
            search = args.get("search","").strip()[:255]
            size = args.get("size","10")
            size = int(size) if size in ("10","25","50","100") else 10
            addresses = {}
            for p in history.projects():
                name = p["name"]
                websites = [t["url"] for t in history.targets(name)]
                if search and not any(search.casefold() in s.casefold() for s in [name,*websites]):
                    continue
                addresses[name] = websites[0] if websites else ""
                history_rows = runs(name)
                latest = next(iter(history_rows), None)
                summary = saved_audit(latest, detail(latest["id"]), artifact) if latest else None
                if summary and summary["rules"] is not None:
                    excluded,hidden=sa.choices(history,name)
                    after=read(history_rows,latest["id"])
                    sa.summarize(summary,analyze(after,sa.evidence(detail(latest["id"]),artifact),
                                               excluded=excluded,hidden=hidden))
                    for previous in history_rows[1:]:
                        manifest = detail(previous["id"])["manifest"]
                        if (audit_scope(manifest) != summary["scope"] or
                                not {"findings.json", "snapshot.jsonl"} <= set(manifest["artifacts"])):
                            continue
                        try:
                            before = read(history_rows, previous["id"])
                            prior=analyze(before,sa.evidence(detail(previous["id"]),artifact),excluded=excluded)
                            if sa.compatible(detail(latest["id"])["manifest"],manifest):
                                summary["prior"]=sa.coverage(prior)
                            summary["change"] = Counter(s for _, _, s in changes(before, after))
                            summary["base"] = previous["id"]
                        except (OSError, ValueError, HTTPException):
                            pass
                        break
                cards.append((name, summary, active.get(name)))
            if order in ("started", "observed", "health", "ai_health", "errors", "warnings_count", "findings","https","crawlability"):
                def value(card):
                    return (card[1] or {}).get(order)
                cards.sort(key=lambda c: value(c) or ("" if order == "started" else 0), reverse=order != "health")
                cards.sort(key=lambda c: value(c) is None)
            else:
                cards.sort(key=lambda c: c[0].casefold())
            page = args.get("page","1")
            pages = max(1,(len(cards)+size-1)//size)
            current = min(pages,max(1,int(page))) if len(page)<9 and page.isdecimal() else 1
            def portfolio_link(**changes):
                return link(project, **(dict(search=search,size=size,order=order,page=current)|changes))
            return render("seo_report", **ctx, cards=cards, visible=cards[(current-1)*size:current*size],
                          order=order, addresses=addresses, search=search, size=size, current_page=current,
                          pages=pages, portfolio_link=portfolio_link)
        if not project:
            raise HTTPException(404)
        items = runs(project)
        targets = history.targets(project)
        start = targets[0]["url"] if targets else ""
        if args.get("setup") and args.get("start_url"):
            start = args["start_url"]
            try:
                HttpOrigin.from_url(start)
            except ValueError as exc:
                raise HTTPException(400,"Enter a website URL without login details.") from exc
        ctx.update(items=items, job=job, jid=jid, target=start,
                   setup=vars(job.setup) if job else {}, rid=rid)
        if not rid:
            return render("seo_report", **ctx)
        rule, url, section = args.get("rule",""), args.get("url"), args.get("section","overview")
        ctx.update(audit_workspace(items, rid, "results", rule, project, detail, artifact))
        meta = ctx["selected_audit"]
        ctx.update(setup=detail(rid)["manifest"]["parameters"], section=section, rule=rule)
        if meta["rules"] is not None:
            audit = read(items, rid)
            response=sa.build_view(ctx,args,history,project,items,audit,detail,artifact,read)
            if response is not None:
                return response
            if meta["rules"]:
                ranked = sorted(meta["rules"], key=lambda r: (issue_priority(r)[0], -r["urls"], r["rule"]))
                ctx.update(priority=[(r, *issue_priority(r)[1:]) for r in ranked if r["urls"]][:3])
            pages = [p for p in audit.pages if not rule or rule in p.rules]
            ctx.update(pages=pages, reviews={(r["page_key"],r["rule"]):r for r in history.finding_reviews(project)})
            if url:
                page = find(audit, url)
                if usable(page) and page.observed_at:
                    captures = {}
                    for run in history.list_runs(project,archived=False):
                        if run["tool"]==dom.TOOL:
                            params = detail(run["id"])["manifest"]["parameters"]
                            if params.get("audit")==rid and params.get("url")==url:
                                captures[run["id"]] = params["observed"]
                    if page.browser.get("observed"):
                        captures["auto"]=page.browser["observed"]
                    chosen = args.get("rendered") or next(iter(captures),"")
                    if chosen and chosen not in captures:
                        raise HTTPException(404,"Unknown capture for this audit page.")
                    script = Path(__file__).with_name("render_capture.js").read_text("utf8")
                    ctx.update(bookmark="javascript:"+quote(script,safe=""),captures=captures,chosen=chosen)
                    if chosen:
                        capture = page.browser if chosen=="auto" else json.loads(artifact(detail(chosen),dom.FILE).read_text("utf8"))
                        ctx.update(rendered=dom.comparison(capture,page))
                evidence = list(observations(project,url))
                performance = performance_history([r for r in evidence if r[0]["tool"]!=tools.URL_INSPECTION.id],url)
                if args.get("performance_csv"):
                    return table_export("page-performance",["Audit","Page","Run","Source","Kind","Device","Measured URL",
                        "Version","Throttling","Start","End","Retrieved","Status","Metric","Value","Unit","Baseline run",
                        "Baseline end","Change","Comparison note"],
                        ([rid,url,r["run"],r["source"],"field p75" if r["field"] else "lab",r["device"],r["final"],
                          r["version"],r["throttle"],r["start"],r["end"],r["retrieved"],r["status"],label,
                          metric.get("value"),metric.get("unit"),r["base"],r["baseline"],metric.get("delta"),r["reason"]]
                         for r in performance for label,metric in (r["metrics"] or {"":{}}).items()))
                ctx.update(focus=page,schema_focus=observation(page), fingerprint=page.fingerprint,
                           performance=performance,observations=[r for r in evidence if r[0]["tool"]==tools.URL_INSPECTION.id],
                           findings=[f for f in audit.findings if page.evidence_id in f.evidence_ids])
            if section=="schema":
                category = args.get("category","All")
                if category not in ("All",*CATEGORIES):
                    raise HTTPException(400,"Unknown structured data category.")
                rows = [observation(p) for p in audit.pages]
                selected = [r for r in rows if category in ("All",r["status"])]
                if args.get("download"):
                    return table_export("structured-data",["Audit","Page","Coverage or result","Block","State",
                        "Types","Error","Line","Column","Evidence"],
                        ([rid,p.url,r["status"],i if b else None,b.get("state"),", ".join(b.get("types",[])),
                          b.get("error"),b.get("line"),b.get("column"),p.evidence_id]
                         for r in selected for p in (r["page"],) for i,b in enumerate(p.schema or ({},),1)))
                ctx.update(schema_rows=selected,schema_categories=CATEGORIES,category=category,
                           schema_counts=Counter(r["status"] for r in rows))
            if section=="links":
                category = args.get("category","All")
                options = ("All","HTTP error","Redirect","Unobserved","Inconclusive","Ambiguous","Direct")
                if category not in options:
                    raise HTTPException(400,"Unknown link status.")
                try:
                    offset = max(0,int(args.get("offset","0")))
                except ValueError:
                    raise HTTPException(400,"Invalid link offset.") from None
                if args.get("download"):
                    return table_export("internal-links",["Audit","Source","Destination","Status","First HTTP","Final HTTP",
                        "Final URL","Anchor","Placement","Rel","Source evidence","Destination evidence"],
                        ([rid,r["source"].url,r["url"],r["status"],p.first_status if p else None,p.status if p else None,
                          p.final_url if p else "",r["detail"].get("anchor"),r["detail"].get("placement"),
                          r["detail"].get("rel"),r["source"].evidence_id,p.evidence_id if p else ""]
                         for r in links(audit.pages) if category in ("All",r["status"]) for p in (r["page"],)))
                counts = Counter()
                visible = []
                for row in links(audit.pages):
                    counts["All"] += 1
                    counts[row["status"]] += 1
                    if category in ("All",row["status"]) and offset<counts[category]<=offset+50:
                        visible.append(row)
                ctx.update(link_rows=visible,link_counts=counts,category=category,options=options,offset=offset,
                           incomplete=sum(not (usable(p) and p.links_complete) for p in audit.pages))
            if section=="duplicates":
                groups = list(duplicate_groups(audit.pages))
                if args.get("download"):
                    return table_export("audit-duplicates",["Audit","Group","Field","Value","URL","Indexability","Evidence"],
                        ([rid,n,g["label"],g["value"],p.url,p.indexability_text,p.evidence_id]
                         for n,g in enumerate(groups,1) for p in g["members"]))
                ctx.update(duplicate_groups=groups)
            if section == "compare":
                older = []
                position = next(i for i, r in enumerate(items) if r["id"] == rid)
                for item in items[position+1:]:
                    m = detail(item["id"])["manifest"]
                    if (audit_scope(m) == meta["scope"] and
                            {"findings.json","snapshot.jsonl"} <= set(m["artifacts"])):
                        older.append(item)
                ctx.update(older=older)
                if older:
                    base = args.get("base", older[0]["id"])
                    previous = read(older, base)
                    differences = list(changes(previous, audit))
                    check_url, check_rule = args.get("check_url"), args.get("check_rule")
                    if check_url and check_rule:
                        if check_rule not in find(previous, check_url).rules:
                            raise HTTPException(400, "This issue was not observed on that page.")
                        outcome = next((s for u,r,s in differences if (u,r)==(check_url,check_rule)), "Unassessed")
                        ctx.update(verification=dict(url=check_url,rule=check_rule,state=outcome))
                    ctx.update(schema_checks=list(recheck_schema(previous.pages,audit.pages)),
                               link_checks=list(recheck(previous.pages,audit.pages)),
                               duplicate_checks=list(duplicate_groups(previous.pages,audit.pages)),
                               base=base, differences=differences, counts=Counter(s for _, _, s in differences),
                               old_urls={p.url for p in previous.pages}, new_urls={p.url for p in audit.pages})
        return render("seo_report", **ctx)
    return view
