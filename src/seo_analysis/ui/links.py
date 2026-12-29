"""Sherlock off-page reports, scoped imports and manual decisions."""
from collections import Counter, defaultdict
from hashlib import sha256
import json

from fastapi import HTTPException, Request
from fastapi.responses import RedirectResponse
from starlette.concurrency import run_in_threadpool
from starlette.datastructures import UploadFile

from seo_analysis.core import tools
from seo_analysis.research.links import (ATTRIBUTES, CHANGES, inbound_ledger, pair, pair_status, review_flags, transition, network_accounting, network_slice)
from seo_analysis.research.links import bulk_profile, bulk_target, BULK_COLUMNS, explain_best
from seo_analysis.research.links import compare, crawl_rows, edges, normalize, site, endpoint
from seo_analysis.ui.keyword_routes import table_export
from seo_analysis.ui.uploads import export_form, export_input, import_upload

AUDIT_SETTINGS = "studio.backlink-campaign"
WINDOWS = {"5":"Last 5 runs","10":"Last 10 runs","3m":"Last 3 months","12m":"Last 12 months","0":"All runs"}
BULK_TOOL = "studio.link-targets"
BULK_FILE = "targets.json"
BULK_MODES = {"auto":"Auto","domain":"Domain","url":"Exact URL","prefix":"URL prefix"}
BULK_SORT = ("line","pairs","domains","active","follow","nofollow","text","image","form","frame")
REPORTS = {"backlinks":"Backlinks",
           "referring-domains":"Referring Domains","backlink-gap":"Backlink Gap",
           "backlink-audit":"Backlink Audit","link-building":"Link Building"}
TABS = ("Overview","All","Best","Anchors","Indexed pages","Outbound","Bulk","Network")
STAGES = {"audit":("Unreviewed","Keep","Investigate","Dismiss"),
          "prospect":("New","Shortlisted","Contacted","Replied","Acquired","Declined")}
FIELDS = ("link_scope","project","source","target","rivals","panel","ref","q","anchor","dest","stage","direction","blank","destination",
          "baseline","change","status","flag","overlap","pair_key",*ATTRIBUTES)


def link_target(raw, scope):
    if scope=="domain":
        return site(raw), ""
    if scope not in ("url","prefix"):
        raise ValueError("Choose a domain, exact URL or URL prefix.")
    if "#" in raw or not raw.lower().startswith(("https://","http://")):
        raise ValueError("Enter a full HTTP or HTTPS URL without a fragment.")
    url, name = endpoint(raw)
    return name, url


def narrow(rows, domain, url, scope):
    if not url:
        return rows
    def matches(value):
        return value.startswith(url) if scope=="prefix" else value==url
    return [r for r in rows if (r["dest"]!=domain or matches(r["dst"]))
            and (r["ref"]!=domain or matches(r["src"]))]


def compatible(a,b):
    return (a["provider"]==b["provider"] and a["imported"]==b["imported"]
            and a.get("crawl_scope")==b.get("crawl_scope"))


def campaign_series(sources, rid, inbound, window):
    """Compare each run to the latest strictly earlier successful date."""
    selected = sources[rid]
    keys = sorted((k for k,m in sources.items() if m["status"]=="succeeded"
                   and compatible(m,selected)
                   and m["day"]<selected["day"]),
                  key=lambda k:(sources[k]["day"],sources[k]["retrieved"],k),reverse=True)
    if selected["status"]!="succeeded":
        return []
    keys.insert(0,rid)
    if window in ("3m","12m"):
        year,month,_ = map(int,selected["day"].split("-"))
        start = year*12 + month - int(window[:-1])
        since = f"{start//12:04d}-{start%12+1:02d}-01"
        keys = [k for k in keys if sources[k]["day"]>=since]
    elif int(window):
        keys = keys[:int(window)]
    rows = []
    prior = current = None
    for key in reversed(keys):
        day = sources[key]["day"]
        if current and current["day"]!=day:
            prior = current
        sample = inbound(key)
        statuses = pair_status(sample)
        delta = Counter(transition(prior["statuses"].get(k),v) for k,v in statuses.items()) if prior else {}
        current = dict(key=key,day=day,statuses=statuses,pairs=len(statuses),
                       domains=len({r["ref"] for r in sample}),active=sum(s=="Active" for s in statuses.values()),
                       baseline=prior["key"] if prior else "",changes=delta,
                       missing=len(prior["statuses"].keys()-statuses.keys()) if prior else None)
        rows.append({k:v for k,v in current.items() if k!="statuses"})
    return rows[::-1]


def identity(row):
    return sha256(json.dumps(pair(row)).encode()).hexdigest()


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
                crawl_scope=None if imported else tuple(p.get(key) for key in
                    ("source","sitemap","kind","link_crawl","max_depth","limit")),
                filename=filename, retrieved=r["started"], imported=imported, warnings=m.get("warnings",[]))
        return sources

    def read(sources,rid,accounting=None):
        if rid not in sources:
            raise HTTPException(404,"Unknown project link source.")
        meta = sources[rid]
        path = artifact(detail(rid),meta["filename"])
        raw = json.loads(path.read_text("utf8"))["rows"] if meta["imported"] else crawl_rows(path)
        return normalize(raw,accounting)

    @app.post("/seo/links/targets")
    async def save_targets(request: Request):
        from seo_analysis.ui.seo_reports import publish
        async with export_form(request) as f:
            verify(f.get("token"))
            project,rid = f.get("project"), f.get("source")
            if not project or rid not in catalog(project):
                raise HTTPException(404,"Unknown project source.")
            mode = f.get("mode","auto")
            raw = f.get("targets","")
            upload = f.get("file")
            if isinstance(upload,UploadFile) and upload.filename:
                if raw.strip():
                    raise HTTPException(400,"Choose a file or paste targets.")
                try:
                    raw = (await upload.read(1_000_001)).decode("utf-8-sig")
                except UnicodeError:
                    raise HTTPException(400,"Use UTF-8 text.") from None
            if len(raw.encode("utf8"))>1_000_000:
                raise HTTPException(413,"Limit the target list to 1 MB.")
            lines = [[i,s.strip()] for i,s in enumerate(raw.splitlines(),1) if s.strip()]
            if not 1<=len(lines)<=200 or mode not in BULK_MODES:
                raise HTTPException(400,"Choose a scope and supply 1 to 200 targets.")
            for line in lines:
                try:
                    bulk_target(line[1],mode)
                except (ValueError,UnicodeError):
                    line[1]="[invalid input]"
            data = dict(lines=lines,mode=mode)
            identity = sha256(json.dumps([project,BULK_TOOL,data]).encode()).hexdigest()
            batch = await run_in_threadpool(publish,history,project,identity,BULK_TOOL,
                BULK_FILE,data,{"mode":mode},{"targets":len(lines)})
        return RedirectResponse(link("backlinks",project=project,panel="Bulk",source=rid,batch=batch),303)

    @app.post("/seo/links/campaign")
    async def save_campaign(request: Request):
        from seo_analysis.ui.seo_reports import publish
        f = await form(request,max_bytes=32000)
        project, rid = f.get("project"),f.get("source")
        if not project or rid not in (sources:=catalog(project)):
            raise HTTPException(404,"Unknown project source.")
        name = f.get("name","").strip()
        mode, scope, window = f.get("mode"),f.get("link_scope"),f.get("window")
        if not 1<=len(name)<=80 or mode not in ("fixed","latest") or window not in WINDOWS:
            raise HTTPException(400,"Choose a source rule, history window and name of up to 80 characters.")
        try:
            domain,url = link_target(f.get("target","").strip(),scope)
        except ValueError as exc:
            raise HTTPException(400,str(exc)) from exc
        meta = sources[rid]
        config = dict(name=name,target=url or domain,link_scope=scope,mode=mode,window=window,
                      provider=meta["provider"],imported=meta["imported"],source=rid if mode=="fixed" else "")
        digest = sha256(json.dumps([project,AUDIT_SETTINGS,config],sort_keys=True).encode()).hexdigest()
        key = await run_in_threadpool(publish,history,project,digest,AUDIT_SETTINGS,
                                      "campaign.json",config,config,{"campaigns":1})
        return RedirectResponse(link("backlink-audit",project=project,open_campaign=key),303)

    @app.post("/seo/links/import")
    async def upload(request: Request):
        async with export_form(request) as f:
            verify(f.get("token"))
            project, report = f.get("project"),f.get("report")
            if project not in {p["name"] for p in history.projects()} or report not in REPORTS:
                raise HTTPException(404)
            try:
                link_target(f.get("target","").strip(),f.get("link_scope","domain"))
                result = await run_in_threadpool(import_upload,history.workspace,f.get("file"),
                                                 export_input(f,"backlinks"),project=project)
                if "dataset.json" not in result.artifacts:
                    raise ValueError(next(iter(result.warnings),"Import failed."))
            except ValueError as exc:
                raise HTTPException(400,str(exc)) from exc
        return RedirectResponse(link(report,project=project,source=result.run_id,target=f.get("target"),link_scope=f.get("link_scope")),303)

    @app.post("/seo/links/review")
    async def decide(request: Request):
        f = await form(request,max_bytes=32000)
        project, rid = f.get("project"),f.get("source")
        kind, decision, ref = f.get("kind"),f.get("decision"),f.get("domain")
        if not project or kind not in STAGES or decision not in STAGES[kind]:
            raise HTTPException(400,"Invalid decision.")
        rows,_ = await run_in_threadpool(read,catalog(project),rid)
        try:
            scope = f.get("link_scope","domain")
            target,target_url = link_target(f.get("target","").strip(),scope)
            rows = narrow(rows,target,target_url,scope)
            sites = {target} if kind=="audit" else {target,*[site(s) for s in f.get("rivals","").splitlines() if s.strip()]}
        except ValueError as exc:
            raise HTTPException(400,"Invalid target.") from exc
        rule = "links."+kind+"."+target
        key = f.get("pair_key","")
        if key:
            if kind!="audit" or not any(r["dest"]==target and r["ref"]==ref and identity(r)==key for r in rows):
                raise HTTPException(404,"Unknown link pair.")
            rule = "links.pair."+target
        prior = history.task(project,rule,key or ref)
        if not (kind=="prospect" and prior) and not any(r["ref"]==ref and r["dest"] in sites for r in rows):
            raise HTTPException(404,"No supporting observation.")
        note = f.get("note","").strip()[:500]
        history.save_task(project,rule,key or ref,action=decision,title=ref,note=note,
                              progress=decision,baseline_run=rid,link_event=f"{decision} | {note} | {rid}")
        dest = "backlink-audit" if kind=="audit" else "link-building"
        values = {k:f.get(k) for k in FIELDS if k!="pair_key"}
        return RedirectResponse(link("backlinks" if key else dest,**values),303)

    def view(request,ctx,render):
        project, report = ctx["project"],ctx["report"]
        args = request.query_params
        sources = catalog(project) if project else {}
        rid = args.get("source") or next(iter(sources),"")
        targets = history.targets(project) if project else []
        raw = args.get("target") or (targets[0]["url"] if targets else "")
        raw = raw.strip()
        scope = args.get("link_scope","domain")
        if report=="backlink-audit" and project:
            saved = {r["id"]:detail(r["id"])["manifest"]["parameters"]
                     for r in history.list_runs(project,archived=False)
                     if r["tool"]==AUDIT_SETTINGS and r["status"]=="succeeded"}
            ctx.update(campaigns=saved)
            key = args.get("open_campaign")
            if key:
                if key not in saved:
                    raise HTTPException(404,"Unknown project campaign.")
                config = saved[key]
                domain,url = link_target(config["target"],config["link_scope"])
                chosen = config["source"]
                if config["mode"]=="latest":
                    candidates = sorted((k for k,s in sources.items() if s["status"]=="succeeded"
                        and (s["provider"],s["imported"])==(config["provider"],config["imported"])),
                        key=lambda k:(sources[k]["day"],sources[k]["retrieved"],k),reverse=True)
                    for k in candidates:
                        sample = narrow(read(sources,k)[0],domain,url,config["link_scope"])
                        if any(r["dest"]==domain for r in sample):
                            chosen = k
                            break
                if chosen in sources:
                    return RedirectResponse(link(report,project=project,source=chosen,target=config["target"],
                        link_scope=config["link_scope"],audit_tab="Overview",window=config["window"]),303)
                ctx.update(unavailable=config)
                raw,scope,rid = config["target"],config["link_scope"],""
        ctx.update(history_windows=WINDOWS)
        def show(**extra):
            return render("seo_report",**(ctx | dict(link_reports=REPORTS,sources=sources,rid=rid,raw=raw,link_scope=scope) | extra))
        if rid and rid not in sources:
            raise HTTPException(404,"Unknown project link source.")
        if report=="backlinks" and args.get("panel")=="Bulk" and rid:
            batches = {r["id"]:r["started"] for r in history.list_runs(project,archived=False)
                       if r["tool"]==BULK_TOOL and r["status"]=="succeeded"}
            batch = args.get("batch","")
            if batch and batch not in batches:
                raise HTTPException(404,"Unknown project target list.")
            if batch:
                targets_file = json.loads(artifact(detail(batch),BULK_FILE).read_text("utf8"))
                sort = args.get("bulk_sort","line")
                if sort not in BULK_SORT:
                    raise HTTPException(400,"Unknown bulk sort.")
                sample,skipped = read(sources,rid)
                results = bulk_profile(sample,targets_file["lines"],targets_file["mode"],sort)
                meta = sources[rid]
                if args.get("download"):
                    return table_export("bulk-targets",[*BULK_COLUMNS.values(),"Source","Observed","Provider","Source status"],
                        ([*(r.get(k) for k in BULK_COLUMNS),rid,meta["day"],meta["provider"],meta["status"]] for r in results))
                current = dict(project=project,panel="Bulk",source=rid,batch=batch,bulk_sort=sort)
                ctx.update(bulk_rows=results,bulk_fields=BULK_COLUMNS,bulk_sort=sort,bulk_meta=meta,
                           bulk_mode=targets_file["mode"],bulk_skipped=skipped,
                           bulk_view=dict(key=sha256(json.dumps([project,rid,batch]).encode()).hexdigest(),
                                          target="Bulk Analysis",source=rid,period=meta["day"]),
                           bulk_href=lambda **changes:link("backlinks",**(current|changes)))
            ctx.update(bulk_modes=BULK_MODES,batch=batch,batches=batches,bulk_sorts=BULK_SORT)
            if batch or (not args.get("rivals") and not args.get("matrix") and not args.get("download")):
                return show(bulk_only=True)
        if not rid and not args.get("lookup"):
            return show()
        try:
            target,target_url = link_target(raw,scope) if raw else ("","")
            rivals = list(dict.fromkeys(site(s) for s in args.get("rivals","").splitlines() if s.strip()))
            bulk = report=="backlinks" and args.get("panel")=="Bulk"
            if bulk and len(rivals)>49:
                raise ValueError("Choose at most 50 domains in Bulk.")
            if target in rivals or (not bulk and len(rivals)>4):
                raise ValueError("Choose up to four other domains.")
        except ValueError as exc:
            return show(error=str(exc))
        if not target:
            return show(error="Enter the target domain.")
        if not rid:
            return show(lookup=True)
        readiness = []
        coverage_by_day = defaultdict(Counter)
        providers_by_day = defaultdict(lambda: defaultdict(set))
        if args.get("lookup") or (report=="backlink-audit" and args.get("audit_tab")=="About"):
            for key,info in sources.items():
                sample,invalid = read(sources,key)
                subset = narrow(sample,target,target_url,scope)
                inbound = {pair(r) for r in subset if r["dest"]==target}
                outbound_pairs = {pair(r) for r in subset if r["ref"]==target}
                if args.get("audit_tab")=="About" and info["status"]=="succeeded":
                    coverage_by_day[info["day"]].update(inbound)
                    for edge in inbound:
                        providers_by_day[info["day"]][edge].add((info["provider"],info["imported"]))
                readiness.append(dict(id=key,meta=info,inbound=len(inbound),outbound=len(outbound_pairs),
                                      invalid=invalid))
            readiness.sort(key=lambda r:(r["meta"]["day"],r["meta"]["retrieved"]),reverse=True)
            if args.get("lookup") and not args.get("source"):
                rid = next((s["id"] for s in readiness if s["inbound"]),readiness[0]["id"])
        current_counts = Counter()
        rows, skipped = read(sources,rid,current_counts)
        rows = narrow(rows,target,target_url,scope)
        sites = [target,*rivals]
        panel = args.get("panel","All")
        if report not in ("sources-overview","backlinks"):
            panel = "All"
        if panel not in TABS:
            raise HTTPException(400)
        state = {k:args.get(k,"") for k in FIELDS}
        state.update(project=project,source=rid,target=target_url or target,link_scope=scope,rivals="\n".join(rivals),panel=panel)
        state.pop("pair_key")
        if report=="backlink-audit":
            state["audit_tab"]=args.get("audit_tab","Audit")
            if state["audit_tab"] not in ("Audit","Overview","About"):
                raise HTTPException(400,"Unknown audit tab.")
        def go(dest_report=report,**changes):
            if "target" in changes and target_url:
                if changes["target"]==target:
                    changes["target"]=target_url
                else:
                    changes["link_scope"]="domain"
            if len(sites)>5 and (dest_report!=report or changes.get("panel",panel)!="Bulk"):
                changes.setdefault("rivals","")
            if dest_report!=report or "panel" in changes:
                changes.setdefault("overlap","")
            if changes.get("panel",panel)=="Bulk" and panel=="Bulk":
                changes.setdefault("matrix",1)
            if changes.get("panel",panel)!="Network":
                for k in ("node","center","depth","limit","ref_page"):
                    changes[k]=""
            if changes.get("panel")=="Network":
                changes["direction"]=""
            if "source" in changes:
                changes.setdefault("baseline","")
                changes.setdefault("change","")
            if "ref" in changes and not changes["ref"]:
                changes.setdefault("blank","")
                changes.setdefault("destination","")
            return link(dest_report,**(state|changes))
        outbound = panel=="Outbound" or (report in ("sources-overview","backlinks") and state["direction"]=="out")
        needle = state["q"].casefold()
        meta = sources[rid]
        union = coverage_by_day[meta["day"]]
        providers = providers_by_day[meta["day"]]
        earlier = {k:s for k,s in sources.items() if s["day"]<meta["day"]
                   and compatible(s,meta)
                   and s["status"]==meta["status"]=="succeeded"}
        series = []
        window = args.get("window","10")
        if (state.get("audit_tab")=="Overview" or panel=="Overview") and not outbound:
            if window not in WINDOWS:
                raise HTTPException(400,"Unknown history window.")
            state["window"] = window
            def inbound_sample(key):
                sample = rows if key==rid else narrow(read(sources,key)[0],target,target_url,scope)
                return [r for r in sample if r["dest"]==target]
            series = campaign_series(sources,rid,inbound_sample,window)
            if args.get("series_csv"):
                return table_export("campaign-history",["Target","Scope","Provider","Date","Run","Pairs",
                    "Referring domains","Active","Baseline run",*CHANGES,"Absent from sample"],
                    ([target_url or target,scope,meta["provider"],r["day"],r["key"],r["pairs"],
                      r["domains"] if r["pairs"] else None,r["active"] if r["pairs"] else None,r["baseline"],
                      *(r["changes"].get(c,0) if r["baseline"] else None for c in CHANGES),r["missing"]] for r in series))
        base = state["baseline"]
        if base and base not in earlier:
            raise HTTPException(400,"Select an earlier successful sample from the same provider, source type and crawl scope.")
        if not base:
            state["change"]=""
        if state["change"] and state["change"] not in CHANGES:
            raise HTTPException(400,"Choose a compatible comparison source and change.")
        earlier_counts = Counter()
        before = narrow(read(sources,base,earlier_counts)[0],target,target_url,scope) if base else []
        if base and not outbound and report in ("backlinks","referring-domains","backlink-audit") and panel not in ("Bulk","Network"):
            ledger = inbound_ledger(before,rows,target,earlier_counts,current_counts)
            ctx.update(ledger=ledger)
            if args.get("ledger_csv"):
                return table_export("link-reconciliation",["Target","Scope","Provider","Earlier date","Current date",
                    "Earlier run","Current run","Referring domain","Domain change","Source URL","Target URL",
                    "Earlier status","Current status","Pair change","Earlier rows","Current rows"],
                    ([target_url or target,scope,meta["provider"],earlier[base]["day"],meta["day"],base,rid,*entry]
                     for entry in ledger["rows"]))
        previous = pair_status(before)
        statuses = pair_status(rows)
        changes = {k:transition(previous.get(k),v) if base else "" for k,v in statuses.items()}
        pair_ids = {key:sha256(json.dumps(key).encode()).hexdigest() for key in statuses}
        flags = defaultdict(set)
        for r in rows:
            flags[pair_ids[pair(r)]].update(review_flags(r,statuses[pair(r)]))
        def attribute(r,k):
            return r["kind" if k=="link_type" else k] or "unknown"
        options = {k:sorted({attribute(r,k) for r in rows}) for k in ATTRIBUTES}
        options.update(status=["Active","Inactive","Unknown","Conflict"],
                       flag=sorted({flag for values in flags.values() for flag in values}))
        filtered = [r for r in rows if (not state["status"] or state["status"]==statuses[pair(r)])
                    and (not state["change"] or changes[pair(r)]==state["change"])
                    and (not state["flag"] or state["flag"] in flags[identity(r)])
                    and all(not state[k] or attribute(r,k)==state[k] for k in ATTRIBUTES)]
        side = "ref" if outbound else "dest"
        missing = len({pair(r) for r in before if r[side]==target} - statuses.keys())
        scoped = [r for r in filtered if (panel=="Network" or r[side]==target)
                  and (not state["ref"] or r["ref"]==state["ref"])
                  and (not state["dest"] or r["dest"]==state["dest"])
                  and (not state["destination"] or r["dst"]==state["destination"])
                  and (not state["blank"] or not r["anchor"])
                  and (not state["anchor"] or r["anchor"]==state["anchor"])
                  and needle in " ".join((r["src"],r["dst"],r["anchor"])).casefold()]
        facets = {}
        if panel=="Overview" and not outbound:
            for field in ("link_type","follow"):
                groups_by_value = defaultdict(set)
                for row in scoped:
                    groups_by_value[attribute(row,field)].add(pair(row))
                facets[field] = sorted(((label,len(pairs)) for label,pairs in groups_by_value.items()),
                                       key=lambda item:(-item[1],item[0]))
        graph = {}
        if panel=="Network":
            try:
                depth = int(args.get("depth","3"))
                limit = int(args.get("limit","18"))
                ref_page = max(1,int(args.get("ref_page","1")))
            except ValueError:
                raise HTTPException(400,"Choose valid graph settings.") from None
            if depth not in (1,2,3) or limit not in (18,36,72):
                raise HTTPException(400,"Choose a supported graph depth and domain limit.")
            eligible = scoped
            scoped,graph = network_slice(eligible,target,args.get("center"),args.get("node"),depth,limit)
            reasons_by_edge,counts,distance = network_accounting(rows,eligible,graph)
            graph.update(accounting=counts,connections=len(reasons_by_edge),excluded_rows=len(rows)-len(eligible))
            if args.get("network_csv"):
                included = {id(r) for r in eligible}
                return table_export("network-evidence",
                    ["Source","Provider","Observed","Target","Scope","Center","Depth","Domain limit","Row",
                     "From","To","Referring domain","Destination domain","Destination tier","Pair status",
                     "Passes filters","Connection result","Baseline"],
                    ([rid,meta["provider"],meta["day"],target_url or target,scope,graph["center"],depth,limit,
                      r["row"],r["src"],r["dst"],r["ref"],r["dest"],distance.get(r["dest"]),statuses[pair(r)],
                      "Yes" if id(r) in included else "No",reasons_by_edge[r["ref"],r["dest"]],base] for r in rows))
            incoming = graph["incoming"]
            last = max(1,(len(incoming)+19)//20)
            ref_page = min(ref_page,last)
            graph.update(total=len(incoming),pairs=sum(n for _,n in incoming),last=last,
                         incoming=incoming[(ref_page-1)*20:ref_page*20],
                         height=max(y for x,y in graph["nodes"].values())+34,width=220+245*depth)
            state.update(center=graph["center"],node=graph["active"],depth=depth,limit=limit,ref_page=ref_page)
        best_review = None
        if panel=="Best":
            candidates = scoped
            scoped = [r for r in scoped if statuses[pair(r)]=="Active"]
        selected = edges(scoped,"best" if panel=="Best" else "all")
        if panel=="Best":
            best_review = explain_best(candidates,statuses,selected)
            if args.get("exclusions"):
                return table_export("best-review",["Source","Observed","Row","From","To","Anchor","Pair status","Result","Reasons"],
                    ([rid,meta["day"],r["row"],r["src"],r["dst"],r["anchor"],statuses[pair(r)],
                      "Excluded" if why else "Included"," / ".join(why)] for r,why in best_review["rows"]))
        groups, anchors, pages, network = (defaultdict(set) for _ in range(4))
        for r in selected:
            key = pair(r)
            groups[r["ref"]].add(key)
            pages[r["dst"]].add(key)
            network[r["ref"],r["dest"]].add(key)
            for e in r["evidence"]:
                anchors[e["anchor"]].add(key)
        domains, matrix = compare([r for r in filtered if statuses[pair(r)]!="Conflict"],sites)
        coverage = Counter(r["dest"] for r in rows)
        evidence_counts = Counter()
        active_counts = Counter()
        for (src,dst),status in statuses.items():
            domain = site(dst)
            evidence_counts[domain] += 1
            if status=="Active":
                active_counts[domain] += 1
        prior_counts = Counter(site(dst) for src,dst in previous)
        prior_active = Counter(site(dst) for (src,dst),status in previous.items() if status=="Active")
        pair_counts = Counter(changes[pair(r)] for r in selected)
        if state["overlap"] and report in ("backlink-gap","link-building"):
            matrix = [m for m in matrix if m[2]==state["overlap"]]
        pair_tasks = {r["page_key"]:r for r in history.tasks(project) if r["rule"]=="links.pair."+target}
        reasons = defaultdict(set)
        for r in selected:
            reasons[r["ref"]].update(flags[identity(r)])
        kind = "audit" if report=="backlink-audit" else "prospect"
        rule = "links."+kind+"."+target
        tasks = {r["page_key"]:r for r in history.tasks(project) if r["rule"]==rule}
        if report=="link-building":
            evidence = inbound_ledger(before,rows,target,earlier_counts,current_counts)
            by_domain = {r["domain"]:r for r in evidence["domains"]}
            monitor = []
            for domain,task in sorted(tasks.items()):
                if needle not in domain.casefold() or (state["stage"] and task["progress"]!=state["stage"]):
                    continue
                item = by_domain.get(domain,{})
                now = item.get("last","Absent")
                change = item.get("change","Absent from both") if base else ""
                check = "Review acquisition" if task["progress"]=="Acquired" and now!="Active" else (
                    "Check active link" if now=="Active" and task["progress"]!="Acquired" else "")
                monitor.append(dict(domain=domain,stage=task["progress"],current=now,change=change,
                    prior=item.get("first","Absent") if base else "",check=check,
                    original=task["baseline_run"],count=item.get("after",0)))
            ctx.update(monitor=monitor)
            if args.get("monitor_csv"):
                return table_export("prospect-monitor",["Target","Scope","Provider","Earlier date","Current date",
                    "Earlier run","Current run","Referring domain","Decision","Original run","Earlier evidence",
                    "Current evidence","Current pairs","Change","Check"],
                    ([target_url or target,scope,meta["provider"],earlier[base]["day"] if base else "",meta["day"],
                      base,rid,m["domain"],m["stage"],m["original"],m["prior"],m["current"],m["count"],
                      m["change"],m["check"]] for m in monitor))
        if report in ("link-building","backlink-gap") or panel=="Bulk":
            matrix = [m for m in matrix if (panel=="Bulk" or report=="backlink-gap" or m[2]=="Prospect" or m[0] in tasks or not rivals)
                      and needle in m[0].casefold()]
        else:
            matrix = [(d,[True],"Inbound") for d in sorted(groups)]
        if report=="link-building" and not any(state[k] for k in (*ATTRIBUTES,"flag","status","change","overlap")):
            current = {d for d,_,_ in matrix}
            matrix.extend((d,[False]*len(sites),"Previously reviewed")
                          for d in sorted(tasks.keys()-current) if needle in d.casefold())
        if state["stage"] and report in ("link-building","backlink-audit"):
            matrix = [m for m in matrix if tasks.get(m[0],{}).get("progress",STAGES[kind][0])==state["stage"]]
        if args.get("download"):
            if report=="backlink-audit":
                sites = [target]
            if report in ("backlink-gap","link-building","backlink-audit") or panel=="Bulk":
                return table_export(report,["Source","Observed","Referring domain",*sites,"Overlap","Decision","Note","Target scope","Analyzed target"],
                    ([rid,meta["day"],d,*cells,label,tasks.get(d,{}).get("progress"),tasks.get(d,{}).get("note"),scope,target_url or target]
                     for d,cells,label in matrix))
            return table_export(report,["Source","Observed","Provider","Row","From","To","Domain","Anchor","Rel",
                                        "Follow","Type","Placement","Mobile","Status","Pair status","Baseline","Change","Review flags","Pair decision","Target scope","Analyzed target",
                                        "Graph center","Graph depth","Domain limit"],
                ([rid,meta["day"],meta["provider"],r["row"],r["src"],r["dst"],r["ref"],r["anchor"],r["rel"],
                  r["follow"],r["kind"],r["placement"],r["mobile"],r["status"],statuses[pair(r)],base,changes[pair(r)],", ".join(sorted(flags[identity(r)])),
                  pair_tasks.get(identity(r),{}).get("progress"),scope,target_url or target,
                  graph.get("center"),graph.get("depth"),graph.get("limit")]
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
                    key = pair(r)
                    if key in pairs and r["status"] not in ("lost","removed","inactive"):
                        dates.setdefault(key,set()).add(s["day"])
        summary = {"Anchors":anchors,"Indexed pages":pages,"Network":network}.get(panel,groups)
        summaries = sorted(summary.items(),key=lambda x:(-len(x[1]),x[0]))
        if args.get("sort")=="name":
            state["sort"]="name"
            summaries.sort(key=lambda item:item[0])
        subset = matrix[(page-1)*50:page*50]
        events = {d:history.task_events(tasks[d]["id"]) for d,_,_ in subset if d in tasks}
        pair_events = {identity(r):history.task_events(pair_tasks[identity(r)]["id"])
                       for r in visible if identity(r) in pair_tasks}
        view_key = [project,report,rid,scope,target_url or target,panel,state.get("audit_tab")]
        report_view = dict(key=sha256(json.dumps(view_key).encode()).hexdigest(),
                           target=target_url or target,period=meta["day"],source=rid)
        return show(series=series,window=window,facets=facets,union_count=len(union),repeated=sum(n>1 for n in union.values()),
                    mixed=sum(len(p)>1 for p in providers.values()),best_review=best_review,sightings=bool(args.get('history')),report_view=report_view,readiness=readiness,target_url=target_url,pair_events=pair_events,summaries=summaries[(page-1)*50:page*50],summary_count=len(summary),
                    meta=meta,state=state,go=go,tabs=TABS,sites=sites,groups=groups,anchors=anchors,pages=pages,
                    network=network,domains=domains,entries=subset,entries_count=len(matrix),tasks=tasks,events=events,
                    stages=STAGES[kind],kind=kind,skipped=skipped,edge_count=len(selected),page=page,
                    selected=visible,outbound=outbound,dates=dates,earlier=earlier,options=options,
                    evidence_counts=evidence_counts,active_counts=active_counts,
                    prior_counts=prior_counts,prior_active=prior_active,pair_counts=pair_counts,
                    labels=dict(ATTRIBUTES,status="Pair status",flag="Review flag"),coverage=coverage,
                    change_labels=CHANGES,changes=changes,statuses=statuses,missing=missing,identity=identity,
                    pair_tasks=pair_tasks,reasons=reasons,flags=flags,graph=graph,
                    flag_counts=Counter(f for values in reasons.values() for f in values),
                    decisions=Counter(tasks.get(d,{}).get("progress",STAGES[kind][0]) for d in groups),
                    counts=Counter(statuses[pair(r)] for r in selected),
                    anchor_refs={a:len({site(src) for src,dst in pairs}) for a,pairs in anchors.items()})
    return view
