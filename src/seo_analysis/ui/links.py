"""Studio off-page reports, scoped imports and manual decisions."""
from collections import defaultdict
import json

from fastapi import HTTPException, Request
from fastapi.responses import RedirectResponse
from starlette.concurrency import run_in_threadpool

from seo_analysis.core import tools
from seo_analysis.research.links import compare, crawl_rows, edges, normalize, site
from seo_analysis.ui.keyword_routes import table_export
from seo_analysis.ui.uploads import export_form, export_input, import_upload

REPORTS = {"sources-overview":"Sources Overview","backlinks":"Backlinks",
           "referring-domains":"Referring Domains","backlink-gap":"Backlink Gap",
           "backlink-audit":"Backlink Audit","link-building":"Link Building"}
TABS = ("Overview","All","Best","Anchors","Indexed pages","Outbound","Bulk","Network")
STAGES = {"audit":("Unreviewed","Keep","Investigate","Dismiss"),
          "prospect":("New","Shortlisted","Contacted","Replied","Acquired","Declined")}
FIELDS = ("project","source","target","rivals","panel","ref","q","anchor","dest","stage","direction","blank","destination")


def register_links(app,history,detail,artifact,form,verify,link):
    def catalog(project):
        sources = {}
        for r in history.list_runs(project,archived=False):
            if r["tool"] not in (tools.IMPORT.id,tools.CRAWL.id,tools.AUDIT.id):
                continue
            data = detail(r["id"])
            m = data["manifest"]
            p = m["parameters"]
            imported = r["tool"]==tools.IMPORT.id
            if imported and p.get("kind")!="backlinks":
                continue
            filename = "dataset.json" if imported else "snapshot.jsonl"
            if filename not in m["artifacts"]:
                continue
            sources[r["id"]] = dict(day=p.get("observed") or r["started"][:10],
                provider=p.get("provider") if imported else "Crawl", status=r["status"],
                filename=filename, retrieved=r["started"], imported=imported, warnings=m.get("warnings",[]))
        return sources

    def read(sources,rid):
        if rid not in sources:
            raise HTTPException(404,"Unknown project link source.")
        meta = sources[rid]
        path = artifact(detail(rid),meta["filename"])
        raw = json.loads(path.read_text("utf8"))["rows"] if meta["imported"] else crawl_rows(path)
        return normalize(raw)

    @app.post("/seo/links/import")
    async def upload(request: Request):
        async with export_form(request) as f:
            verify(f.get("token"))
            project, report = f.get("project"),f.get("report")
            if project not in {p["name"] for p in history.projects()} or report not in REPORTS:
                raise HTTPException(404)
            try:
                result = await run_in_threadpool(import_upload,history.workspace,f.get("file"),
                                                 export_input(f,"backlinks"),project=project)
                if "dataset.json" not in result.artifacts:
                    raise ValueError(next(iter(result.warnings),"Import failed."))
            except ValueError as exc:
                raise HTTPException(400,str(exc)) from exc
        return RedirectResponse(link(report,project=project,source=result.run_id,target=f.get("target")),303)

    @app.post("/seo/links/review")
    async def decide(request: Request):
        f = await form(request,max_bytes=32000)
        project, rid = f.get("project"),f.get("source")
        kind, decision, ref = f.get("kind"),f.get("decision"),f.get("domain")
        if not project or kind not in STAGES or decision not in STAGES[kind]:
            raise HTTPException(400,"Invalid decision.")
        rows,_ = await run_in_threadpool(read,catalog(project),rid)
        try:
            target = site(f.get("target",""))
            sites = {target} if kind=="audit" else {target,*[site(s) for s in f.get("rivals","").splitlines() if s.strip()]}
        except ValueError as exc:
            raise HTTPException(400,"Invalid target.") from exc
        rule = "links."+kind+"."+target
        prior = history.task(project,rule,ref)
        if not (kind=="prospect" and prior) and not any(r["ref"]==ref and r["dest"] in sites for r in rows):
            raise HTTPException(404,"No supporting observation.")
        note = f.get("note","").strip()[:500]
        history.save_task(project,rule,ref,action=decision,title=ref,note=note,
                              progress=decision,baseline_run=rid,link_event=f"{decision} | {note} | {rid}")
        dest = "backlink-audit" if kind=="audit" else "link-building"
        return RedirectResponse(link(dest,**{k:f.get(k) for k in FIELDS}),303)

    def view(request,ctx,render):
        project, report = ctx["project"],ctx["report"]
        args = request.query_params
        sources = catalog(project) if project else {}
        rid = args.get("source") or next(iter(sources),"")
        targets = history.targets(project) if project else []
        raw = args.get("target") or (targets[0]["url"] if targets else "")
        def show(**extra):
            return render("seo_report",**(ctx | dict(link_reports=REPORTS,sources=sources,rid=rid,raw=raw) | extra))
        if not rid:
            return show()
        rows, skipped = read(sources,rid)
        try:
            target = site(raw) if raw else ""
            rivals = list(dict.fromkeys(site(s) for s in args.get("rivals","").splitlines() if s.strip()))
            if target in rivals or len(rivals)>4:
                raise ValueError("Choose up to four other domains.")
        except ValueError as exc:
            return show(error=str(exc))
        if not target:
            return show(error="Enter the target domain.")
        sites = [target,*rivals]
        panel = args.get("panel","Overview" if report=="sources-overview" else "All")
        if report not in ("sources-overview","backlinks"):
            panel = "All"
        if panel not in TABS:
            raise HTTPException(400)
        state = {k:args.get(k,"") for k in FIELDS}
        state.update(project=project,source=rid,target=target,rivals="\n".join(rivals),panel=panel)
        def go(dest_report=report,**changes):
            if "ref" in changes and not changes["ref"]:
                changes.setdefault("blank","")
                changes.setdefault("destination","")
            return link(dest_report,**(state|changes))
        outbound = panel=="Outbound" or (report in ("sources-overview","backlinks") and state["direction"]=="out")
        needle = state["q"].casefold()
        scoped = [r for r in rows if (r["ref"] if outbound else r["dest"])==target
                  and (not state["ref"] or r["ref"]==state["ref"])
                  and (not state["dest"] or r["dest"]==state["dest"])
                  and (not state["destination"] or r["dst"]==state["destination"])
                  and (not state["blank"] or not r["anchor"])
                  and (not state["anchor"] or r["anchor"]==state["anchor"])
                  and needle in " ".join((r["src"],r["dst"],r["anchor"])).casefold()]
        selected = edges(scoped,"best" if panel=="Best" else "all")
        groups, anchors, pages, network = (defaultdict(set) for _ in range(4))
        for r in selected:
            pair = r["src"],r["dst"]
            groups[r["ref"]].add(pair)
            pages[r["dst"]].add(pair)
            network[r["ref"],r["dest"]].add(pair)
            for e in r["evidence"]:
                anchors[e["anchor"]].add(pair)
        domains, matrix = compare(rows,sites)
        kind = "audit" if report=="backlink-audit" else "prospect"
        rule = "links."+kind+"."+target
        tasks = {r["page_key"]:r for r in history.tasks(project) if r["rule"]==rule}
        if report in ("link-building","backlink-gap") or panel=="Bulk":
            matrix = [m for m in matrix if (panel=="Bulk" or report=="backlink-gap" or m[2]=="Prospect" or m[0] in tasks or not rivals)
                      and needle in m[0].casefold()]
        else:
            matrix = [(d,[True],"Inbound") for d in sorted(groups)]
        if report=="link-building":
            current = {d for d,_,_ in matrix}
            matrix.extend((d,[False]*len(sites),"Previously reviewed")
                          for d in sorted(tasks.keys()-current) if needle in d.casefold())
        if state["stage"] and report in ("link-building","backlink-audit"):
            matrix = [m for m in matrix if tasks.get(m[0],{}).get("progress",STAGES[kind][0])==state["stage"]]
        meta = sources[rid]
        if args.get("download"):
            if report=="backlink-audit":
                sites = [target]
            if report in ("backlink-gap","link-building","backlink-audit") or panel=="Bulk":
                return table_export(report,["Source","Observed","Referring domain",*sites,"Overlap","Decision","Note"],
                    ([rid,meta["day"],d,*cells,label,tasks.get(d,{}).get("progress"),tasks.get(d,{}).get("note")]
                     for d,cells,label in matrix))
            return table_export(report,["Source","Observed","Provider","Row","From","To","Domain","Anchor","Rel",
                                        "Follow","Type","Placement","Mobile","Status"],
                ([rid,meta["day"],meta["provider"],r["row"],r["src"],r["dst"],r["ref"],r["anchor"],r["rel"],
                  r["follow"],r["kind"],r["placement"],r["mobile"],r["status"]]
                 for item in selected for r in item["evidence"]))
        try:
            page = max(1,int(args.get("page","1")))
        except ValueError:
            raise HTTPException(400) from None
        visible = selected[(page-1)*50:page*50]
        dates = {}
        if args.get("history") and visible:
            pairs = {(r["src"],r["dst"]) for r in visible}
            for run,s in sources.items():
                sample = rows if run==rid else read(sources,run)[0]
                for r in sample:
                    pair = (r["src"],r["dst"])
                    if pair in pairs and r["status"] not in ("lost","removed","inactive"):
                        dates.setdefault(pair,set()).add(s["day"])
        summary = {"Anchors":anchors,"Indexed pages":pages,"Network":network}.get(panel,groups)
        summaries = sorted(summary.items(),key=lambda x:(-len(x[1]),x[0]))
        subset = matrix[(page-1)*50:page*50]
        events = {d:history.task_events(tasks[d]["id"]) for d,_,_ in subset if d in tasks}
        return show(summaries=summaries[(page-1)*50:page*50],summary_count=len(summary),
                    meta=meta,state=state,go=go,tabs=TABS,sites=sites,groups=groups,anchors=anchors,pages=pages,
                    network=network,domains=domains,entries=subset,entries_count=len(matrix),tasks=tasks,events=events,
                    stages=STAGES[kind],kind=kind,skipped=skipped,edge_count=len(selected),page=page,
                    selected=visible,outbound=outbound,dates=dates)
    return view
