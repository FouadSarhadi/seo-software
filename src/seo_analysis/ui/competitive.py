"""Atlas competitive report screens in Sherlock."""
from collections import Counter, defaultdict
from datetime import datetime, timezone
from hashlib import sha256
import json
from urllib.parse import urlsplit

from fastapi import HTTPException

from seo_analysis.core.tools import AUDIT, IMPORT
from seo_analysis.research.links import normalize, edges, site, domain
from seo_analysis.research.panels import AI_TOOL, AI_FILE, answers_model
from seo_analysis.core.urls import url_key
from seo_analysis.research.competitive import snapshot_key, FILTERS, MODES, analyze, index, matches, target
from seo_analysis.analysis.fa_text import tokenize
from seo_analysis.research.competitive_panels import page_contests, rival_changes, paired_reach, observed_channels, matched_pages, rank_bands, panel, trend, PERIODS, history_days
from seo_analysis.storage.keyword_store import KeywordStore, keyword_key
from seo_analysis.ui.catalog_metrics import keyword_metrics
from seo_analysis.ui.audit_read import load_audit
from seo_analysis.ui.keyword_routes import table_export

REPORTS = {"domain-overview":"Domain Overview", "organic-rankings":"Organic Rankings",
           "organic-rankings-2-0":"Organic Rankings 2.0", "top-pages":"Top Pages",
           "compare-domains":"Compare Domains", "keyword-gap":"Keyword Gap"}


def crawl_evidence(url, runs, detail, artifact):
    for run in runs:
        if run["tool"] != AUDIT.id:
            continue
        data = detail(run["id"])
        manifest = data["manifest"]
        if not {"snapshot.jsonl","findings.json"} <= set(manifest["artifacts"]):
            continue
        for name in ("snapshot.jsonl","findings.json"):
            artifact(data,name)
        for page in load_audit(data["directory"],manifest).pages:
            if url_key(page.url) == url:
                return run, page


def supplements(params, runs, detail, artifact, targets):
    """Read only explicitly selected project imports, independently of the search date."""
    options = {"links": {}, "answers": {}}
    for run in runs:
        if run["status"] != "succeeded":
            continue
        rid = run["id"]
        if run["tool"] == AI_TOOL:
            options["answers"][rid] = "Answers imported " + run["started"][:10]
        elif run["tool"] == IMPORT.id:
            source = detail(rid)["manifest"]["parameters"]
            if source.get("kind")=="backlinks":
                options["links"][rid] = f'{source.get("provider")} · {source.get("observed")}'
    state = {key:params[key] for key in options if params.get(key)}
    if any(value not in options[key] for key,value in state.items()):
        raise HTTPException(404,"Unknown project evidence.")
    evidence = dict(extra_sources=options)
    if "links" in state:
        raw = json.loads(artifact(detail(state["links"]),"dataset.json").read_text("utf8"))
        links, skipped = normalize(raw["rows"])
        evidence["link_stats"] = []
        pairs = edges(links)
        for name in dict.fromkeys(map(site,targets)):
            found = [r for r in pairs if r["dest"]==name]
            active = [r for r in found if {x["status"] for x in r["evidence"]}=={"active"}]
            evidence["link_stats"].append((name,len(active),len({r["ref"] for r in active}),len(found)-len(active)))
        evidence["invalid_links"]=skipped
    if "answers" in state:
        rows = json.loads(artifact(detail(state["answers"]),AI_FILE).read_text("utf8"))
        brand = params.get("brand","").strip()
        if len(brand)>120 or len(brand.splitlines())>1:
            raise ValueError("Use one short brand name.")
        state["brand"]=brand
        groups = {}
        for row in rows:
            key = tuple(row[k] for k in ("platform","model","language"))
            groups.setdefault(key,[]).append(row)
        evidence["ai_stats"]=[]
        for key, group in sorted(groups.items()):
            stats = answers_model(group,dict(brands=brand))
            dates = [datetime.fromisoformat(r["observed_at"].replace("Z","+00:00")).astimezone(
                timezone.utc).date().isoformat() for r in group]
            evidence["ai_stats"].append((key, stats["total"],stats["counts"].get(brand),
                len(dict(stats["citations"]).get(site(targets[0]),set())),
                min(dates),max(dates)))
    return state, evidence


def brand_match(query, aliases):
    tokens = " "+" ".join(tokenize(query))+" "
    return next((alias for alias,pattern in aliases if pattern in tokens),"")


def competitor_rows(model, target_name, mode, params, state):
    grouping = params.get("grouping","host")
    order = params.get("peer_order","shared")
    needle = params.get("host_contains","").strip().casefold()
    if grouping not in ("domain","host") or order not in ("shared","overlap","reach"):
        raise HTTPException(400,"Unknown competitor grouping or sort.")
    thresholds = []
    for key,limit in (("min_shared",1000000),("min_overlap",100)):
        raw = params.get(key) or "0"
        if len(raw)>7 or not raw.isdecimal() or int(raw)>limit:
            raise HTTPException(400,"Enter whole numbers for shared queries and overlap (0 to 100%).")
        thresholds.append(int(raw))
    minimum,percent = thresholds
    state.update(grouping=grouping,peer_order=order,host_contains=needle,min_shared=minimum,min_overlap=percent)
    own = model["counts"][target_name]
    grouped = defaultdict(set)
    for host,queries in model["host_queries"].items():
        name = domain(host) if grouping=="domain" else host
        if name==target_name and grouping==mode:
            continue
        if mode=="domain" and (name==target_name or name.endswith("."+target_name)):
            continue
        if needle in name.casefold():
            grouped[name].update(queries)
    result = []
    for name,queries in grouped.items():
        shared = len(queries & own)
        union = len(queries)+len(own)-shared
        if shared>=minimum and 100*shared>=percent*union:
            result.append((name,len(queries),shared))
    def sort_key(row):
        name,total,shared = row
        key = {"shared":shared,"reach":total,"overlap":shared/(len(own)+total-shared)}[order]
        return (-key,-shared,-total,name)
    return sorted(result,key=sort_key)


def competitive(params, context, render, history, load_bundle, detail, artifact, runs, link):
    report, project, datasets = context["report"], context["project"], context["datasets"]
    ctx = dict(context, reports=REPORTS, modes=MODES, filters=FILTERS, requested_target=params.get("target","")[:512])
    def show(**extra):
        return render("seo_report", **(ctx | extra))

    websites = history.targets(project) if project else []
    default_url = websites[0]["url"] if websites else ""
    if report == "domain-overview":
        ctx["requested_mode"] = params.get("mode","domain")
        try:
            requested = ctx["requested_target"] or (urlsplit(default_url).hostname if default_url else "")
            if requested:
                value = target(requested,params.get("mode","domain"))
                ctx.update(requested_target=value, research_host=urlsplit(value).hostname if "://" in value else value, audit_start=value if "://" in value else "https://"+value)
        except ValueError:
            ctx.update(start_error="Enter a domain or a complete website URL.")
    dataset = params.get("dataset") or (datasets[0]["id"] if datasets else "")
    if report == "domain-overview" and params.get("auto_scope") and not params.get("dataset") and datasets:
        prefs = history.search_defaults(project)
        if prefs:
            dated = []
            for item in datasets:
                candidate = load_bundle(project,item["id"])
                available, _ = index(candidate)
                for choice, observed in available.items():
                    if choice[1:3] == (prefs["market"],prefs["language"]):
                        # Prefer a sample collected for the website or containing an actual match.
                        day = max(observed)
                        host = ctx.get("research_host")
                        linked = bool(host and (candidate.target.casefold()==host or any(
                            r.kind=="organic" and matches(urlsplit(r.url).hostname or "",url_key(r.url),
                                                         ctx["requested_target"],ctx["requested_mode"])
                            for capture in observed[day].values() for r in capture.results)))
                        dated.append((linked,day,len(observed[day]),item["started"],item["id"],choice))
            if not dated:
                return show(datasets=[], missing_market=prefs)
            _,_,_,_,dataset,auto_choice = max(dated)
            ctx["auto_key"] = sha256(json.dumps(auto_choice).encode()).hexdigest()[:16]
    if not dataset:
        if params.get("inspect") or params.get("download"):
            raise HTTPException(404,"No saved observations.")
        return show()
    if dataset not in {d["id"] for d in datasets}:
        raise HTTPException(404,"Unknown project corpus.")
    bundle = load_bundle(project,dataset)
    corpora, excluded = index(bundle)
    scopes = {sha256(json.dumps(k).encode()).hexdigest()[:16]: k for k in sorted(corpora)}
    ctx.update(dataset=dataset, bundle=bundle, scopes=scopes, excluded=excluded)
    if not scopes:
        return show()
    focus = params.get("focus_capture")
    if focus:
        match = next(((k,d) for k,s in scopes.items() for d,values in corpora[s].items()
                      if any(c.id==focus for c in values.values())),None)
        if not match:
            return show(scopes={}, focus_error="This capture is incomplete, superseded or outside verified coverage.")
    key = match[0] if focus else params.get("scope") or ctx.get("auto_key") or max(
        scopes, key=lambda k: (max(corpora[scopes[k]]), len(corpora[scopes[k]][max(corpora[scopes[k]])]), scopes[k][-1]))
    if key not in scopes:
        raise HTTPException(404,"Unknown measurement scope.")
    scope = scopes[key]
    days = corpora[scope]
    day = match[1] if focus else params.get("day") or max(days)
    mode = params.get("mode","domain")
    default = default_url or bundle.target
    try:
        fallback = urlsplit(default if "://" in default else "//"+default).hostname or ""
    except ValueError:
        fallback = ""
    primary = params.get("target",fallback).strip()
    rivals = params.get("rivals","").strip()
    term = params.get("q","").strip()
    section = params.get("section","overview")
    if report == "domain-overview" and section not in ("overview","growth","countries"):
        section = "overview"
    segment = params.get("segment","All") if report=="keyword-gap" else "All"
    topic = params.get("topic","")
    order = params.get("order","keyword")
    if order not in ("keyword","rank","opportunity"):
        raise HTTPException(400,"Unknown sort.")
    state = dict(order=order, project=project,dataset=dataset,scope=key,day=day,mode=mode,target=primary,
                 rivals=rivals,q=term,section=section,segment=segment,topic=topic)
    peers = [t.strip() for t in rivals.splitlines() if t.strip()]
    target_modes = [mode]
    if report=="keyword-gap":
        if any(f"rival{i}" in params for i in range(1,5)):
            pairs = [(params.get(f"rival{i}","").strip(),params.get(f"match{i}") or mode)
                     for i in range(1,5) if params.get(f"rival{i}","").strip()]
            peers = [name for name,_ in pairs]
            state["rivals"] = "\n".join(peers)
            target_modes.extend(m for _,m in pairs)
        else:
            default_mode = "host" if params.get("peer")=="host" else mode
            target_modes.extend(params.get(f"match{i}") or default_mode for i in range(1,len(peers)+1))
        for i,m in enumerate(target_modes[1:],1):
            if m!=mode:
                state[f"match{i}"]=m
        ctx.update(peer_names=peers,target_modes=target_modes)
    else:
        target_modes.extend([mode]*len(peers))
    def href(dest=report, **changes):
        if report in ("organic-rankings","keyword-gap") and dest not in ("organic-rankings","keyword-gap"):
            changes.update(aliases="",branding="",metrics="",intent="",min_demand="")
        if dest!=report or changes.get("section",section)!="competitors":
            for k in ("grouping","peer_order","host_contains","min_shared","min_overlap"):
                changes[k]=""
        if report=="domain-overview" and dest!=report:
            changes["granularity"]=""
            changes.setdefault("section","overview")
        if report in ("organic-rankings","keyword-gap") and ("day" in changes or "scope" in changes):
            changes.update(metrics="",intent="",min_demand="")
        if report=="keyword-gap" and dest!=report:
            if any(m!=mode for m in target_modes):
                changes.setdefault("rivals","")
            for k in ("match1","match2","match3","match4","metrics","intent","min_demand"):
                changes[k]=""
        if report=="compare-domains":
            if "day" in changes or dest!=report:
                changes.update(from_day="",to_day="")
            if dest!=report:
                changes.update(channel="",interval="")
        return link(dest, **(state | changes))
    ctx.update(state=state, scope=scope, days=sorted(days,reverse=True), go=href)
    try:
        targets = [target(t,m) for t,m in zip([primary,*peers],target_modes,strict=True)]
        if len(targets)>5 or len(set(zip(targets,target_modes)))!=len(targets):
            raise ValueError("Choose one target and up to four distinct competitors or scopes.")
        if report in ("domain-overview","compare-domains"):
            extra, evidence = supplements(params,runs,detail,artifact,targets)
            state.update(extra)
            ctx.update(evidence)
        aliases = []
        branding = "all"
        if report in ("organic-rankings","keyword-gap"):
            raw_aliases = params.get("aliases","").strip()
            branding = params.get("branding","all")
            if branding not in ("all","matched","unmatched"):
                raise ValueError("Choose a brand filter.")
            if raw_aliases:
                if len(raw_aliases)>1000 or len(raw_aliases.splitlines())>20:
                    raise ValueError("Use up to 20 brand phrases and 1,000 characters.")
                for alias in raw_aliases.splitlines():
                    if not alias.strip():
                        continue
                    words = tokenize(alias)
                    if not words:
                        raise ValueError("Enter brand words, one phrase per line.")
                    aliases.append((alias.strip()," "+" ".join(words)+" "))
                state.update(aliases=raw_aliases,branding=branding)
            elif branding!="all":
                raise ValueError("Add at least one brand phrase before filtering.")
        if report in ("keyword-gap","organic-rankings"):
            catalogs, grouped = keyword_metrics(params,runs,detail,artifact,day,scope,state)
            ctx.update(metric_catalogs=catalogs)
            if state.get("metrics") or aliases:
                if day not in days:
                    raise ValueError("Unknown observation date.")
                def eligible(query):
                    if aliases and branding!="all" and bool(brand_match(query,aliases))!=(branding=="matched"):
                        return False
                    found = grouped.get(keyword_key(query),[])
                    if not state.get("intent") and not state.get("min_demand"):
                        return True
                    return (len(found)==1 and (not state.get("intent") or
                            found[0]["intent"].casefold()==state["intent"].casefold())
                            and (not state.get("min_demand") or found[0]["volume"] is not None
                                 and found[0]["volume"]>=int(state["min_demand"])))
                days = {**days,day:{q:c for q,c in days[day].items() if eligible(q)}}
        model = analyze(days,day,targets,mode,term,segment,topic,target_modes=target_modes)
        if report in ("organic-rankings","keyword-gap"):
            feature_hits = []
            for sample in model["samples"]:
                sample["alias"]=brand_match(sample["query"],aliases) if aliases else ""
                for result in sample["capture"].results:
                    if result.kind=="feature":
                        url = url_key(result.url)
                        if matches(urlsplit(url).hostname,url,targets[0],mode):
                            feature_hits.append((sample,result))
            ctx.update(feature_hits=feature_hits)
        if report in ("keyword-gap","organic-rankings") and state.get("metrics"):
            for sample in model["samples"]:
                found = grouped.get(keyword_key(sample["query"]),[])
                sample["metric"] = found[0] if len(found)==1 else {}
                sample["metric_status"] = "Matched" if len(found)==1 else "Multiple rows" if found else "Missing"
    except ValueError as exc:
        return show(error=str(exc))
    period = params.get("period","All time")
    if period not in PERIODS:
        raise HTTPException(400,"Unknown history period.")
    window = history_days(days,day,period)
    if period!="All time":
        state["period"]=period
    ctx.update(period=period,periods=PERIODS)
    if report=="compare-domains":
        channel = params.get("channel","organic")
        interval = params.get("interval","days")
        if channel not in ("organic","paid","backlinks") or interval not in ("days","months"):
            raise HTTPException(400,"Choose a valid comparison channel and interval.")
        start = params.get("from_day") or min(window)
        end = params.get("to_day") or day
        if start not in days or end not in days or start>end or end>day:
            raise HTTPException(400,"Choose observation dates in order through the report date.")
        if params.get("from_day") or params.get("to_day"):
            state.update(from_day=start,to_day=end)
        if channel!="organic":
            state["channel"]=channel
        if interval!="days":
            state["interval"]=interval
        ctx.update(channel=channel,interval=interval,start_day=start,end_day=end,
                   channel_days=sorted(d for d in days if d<=day))
        if channel!="backlinks":
            channel_rows = observed_channels({d:v for d,v in days.items() if start<=d<=end},
                                             targets,mode,term,topic,channel,interval)
            ctx.update(channel_rows=channel_rows)
            if params.get("channel_csv"):
                return table_export("channel-evidence",["Corpus","Engine","Market","Language","Device","Depth",
                    "Mode","Channel","Interval","Period","Target","Eligible query-days","Matched query-days",
                    "Results","Date UTC","Query","Capture","Recorded position","URL"],
                    ([dataset,*scope,mode,channel,interval,row["period"],row["target"],row["eligible"],
                      row["hits"],row["slots"],d,q,cid,r.rank if r else None,r.url if r else None]
                     for row in channel_rows for d,q,cid,results in row["records"] for r in results or [None]))
        elif params.get("channel_csv"):
            if not ctx.get("link_stats"):
                raise HTTPException(400,"Choose a backlink sample first.")
            return table_export("peer-backlinks",["Source","Sample","Domain","Active pairs","Referring domains","Excluded pairs"],
                ([state["links"],ctx["extra_sources"]["links"][state["links"]],host,
                  n if n or excluded else None,refs if n or excluded else None,excluded]
                 for host,n,refs,excluded in ctx["link_stats"]))
    if order != "keyword":
        def sort_value(s):
            ranks = s["ranks"] if order=="rank" else s["ranks"][1:]
            return min((v for v in ranks if v),default=1001)
        for group in ("samples","gap_rows"):
            model[group].sort(key=sort_value)
    earlier = sorted((date for date in days if date < day), reverse=True)
    baseline = params.get("baseline") or next(iter(earlier), "")
    if baseline and baseline not in earlier:
        return show(error="Choose a comparison date before the selected date, or use Previous observation.",
                    earlier=earlier)
    previous = {}
    if baseline:
        before = analyze({baseline: days[baseline]}, baseline, targets, mode, term, topic=topic, target_modes=target_modes)
        previous = {row["query"]: row for row in before["samples"]}
    changes = []
    groups = ("All", "Improved", "Declined", "New", "Lost", "Unchanged")
    for row in model["samples"]:
        old = previous.get(row["query"])
        row["previous"] = old
        if not old:
            continue
        start, end = old["ranks"][0], row["ranks"][0]
        if not (start or end):
            continue
        label = ("New" if not start else "Lost" if not end else
                 "Improved" if end < start else "Declined" if end > start else "Unchanged")
        row["movement"] = label
        row["delta"] = start - end if start and end else None
        changes.append(row)
    movement = params.get("movement", "All") if section == "changes" else "All"
    if movement not in groups:
        raise HTTPException(400, "Unknown position filter.")
    if params.get("baseline"):
        state["baseline"] = baseline
    if movement != "All":
        state["movement"] = movement
    change_filter = params.get("change_filter","any") if section=="changes" else "any"
    if change_filter not in ("any","switched","three","ten"):
        raise HTTPException(400,"Unknown movement filter.")
    if change_filter!="any":
        state["change_filter"]=change_filter
    for row in changes:
        row["switched"] = bool(row["previous"]["hits"][0] and row["hits"][0] and
            url_key(row["previous"]["hits"][0][0].url)!=url_key(row["hits"][0][0].url))
    if change_filter=="switched":
        changes = [r for r in changes if r["switched"]]
    elif change_filter!="any":
        threshold = 3 if change_filter=="three" else 10
        changes = [r for r in changes if r["delta"] is not None and abs(r["delta"])>=threshold]
    counts = Counter(r["movement"] for r in changes)
    counts["All"]=len(changes)
    selected_changes = [row for row in changes if movement in ("All", row["movement"])]
    ctx.update(earlier=earlier, baseline=baseline, movement=movement, movements=groups,
               changes=selected_changes, movement_counts=counts,
               common=sum(bool(row["previous"]) for row in model["samples"]))
    if baseline and report in ("domain-overview","organic-rankings") and section not in ("features","competitors"):
        reach = paired_reach(model["samples"],targets,scope[-1])
        ctx.update(reach=reach)
        if params.get("download") and params.get("paired")=="1":
            return table_export("paired-reach",["Corpus","Engine","Market","Language","Device","Depth","Mode",
                "Baseline UTC","Current UTC","Top cutoff","Catalog","Target","Query","Earlier capture",
                "Current capture","Earlier rank","Current rank","Earlier reached","Current reached","Weight status","Volume"],
                ([dataset,*scope,mode,baseline,day,reach["limit"],state.get("metrics",""),*entry]
                 for entry in reach["evidence"]))
    if baseline and len(targets)>1 and (report=="keyword-gap" or
            (report=="compare-domains" and channel=="organic")):
        duels = list(rival_changes(model["samples"],targets,target_modes))
        categories = ("Overtook","Fell behind","Entered or left depth","Tie change","Same standing")
        ctx.update(duels=duels,duel_categories=categories)
        if params.get("download") and params.get("duels")=="1":
            return table_export("rival-changes",["Corpus","Engine","Market","Language","Device","Depth",
                "Baseline UTC","Current UTC","Target","Mode","Rival","Rival mode","Query","Earlier capture",
                "Current capture","Earlier target","Earlier rival","Current target","Current rival",
                "Earlier standing","Current standing","Change"],
                ([dataset,*scope,baseline,day,targets[0],mode,p["rival"],p["mode"],r["query"],r["before"],
                  r["after"],*r["ranks"],r["old"],r["new"],r["change"]] for p in duels for r in p["rows"]))
    totals = Counter(label for s in model["samples"] for label in s["labels"])
    totals["All"] = sum(any(s["ranks"]) for s in model["samples"])
    ctx.update(model, totals=totals, targets=targets, canonical=url_key,
               primary_host=targets[0] if mode in ("host","domain") else urlsplit(targets[0]).hostname)
    own = [s for s in model["samples"] if s["hits"][0]]
    if report=="organic-rankings" and aliases:
        ctx.update(brand_count=sum(bool(s["alias"]) for s in own),ranked_count=len(own))
    bands = rank_bands(scope[-1])
    current = {s["query"]: s for s in model["samples"]}
    ctx.update(matrix=panel(current.values(),targets,bands), bands=bands)
    if report in ("domain-overview", "compare-domains", "organic-rankings") and section in ("overview","positions"):
        if report=="domain-overview":
            granularity = params.get("granularity","days")
            if granularity not in ("days","months"):
                raise HTTPException(400,"Choose daily or monthly history.")
            if granularity=="months":
                state["granularity"]=granularity
                last_days = {d[:7]:d for d in sorted(window)}
                window = {d:window[d] for d in last_days.values()}
        ctx["trends"] = list(trend(window,current,targets,mode,bands))
    if report == "domain-overview":
        def history_date(selected):
            # Keep an explicit baseline only while it remains a valid earlier observation.
            pinned = state.get("baseline","")
            return href(day=selected,baseline=pinned if pinned<selected else "")
        ctx["history_date"] = history_date
        markets = []
        regional = []
        for code, other in scopes.items():
            if other[:1]+other[2:] != scope[:1]+scope[2:] or day not in corpora[other]:
                continue
            data = analyze({day:corpora[other][day]},day,targets,mode,term,topic=topic)
            markets.append((code, other[1], len(data["samples"]),len(data["counts"][targets[0]])))
            matched = current.keys() & {s["query"] for s in data["samples"]}
            regional.append((other[1],len(matched),len(matched & model["counts"][targets[0]]) if matched else None,
                             len(matched & data["counts"][targets[0]]) if matched else None))
        ctx.update(markets=markets,regional=regional)
        if params.get("regional_csv"):
            return table_export("market-coverage",["Corpus","Date UTC","Engine","Market","Language","Device",
                "Depth","Target","Mode","Compared market","Common queries","Ranked here","Ranked there"],
                ([dataset,day,*scope,targets[0],mode,*r] for r in regional))
    if report=="keyword-gap":
        ctx["lists"] = [item for item in KeywordStore(history).lists(project) if item["market"]==scope[1]]
    if report=="top-pages":
        choices = ("All","New","Lost","Gained","Declined","Changed","Stable","Unmeasured")
        selection = params.get("cohort","All")
        if selection not in choices:
            raise HTTPException(400,"Unknown page cohort.")
        if selection!="All":
            state["cohort"]=selection
        contains = params.get("page_url","").strip()
        if contains:
            state["page_url"]=contains
        def include(value):
            return contains.casefold() in value.casefold()
        pages = [p for p in matched_pages(current,previous) if include(p["url"])]
        series,timeline = [],[]
        inspected = params.get("inspect")
        evidence_day = params.get("evidence_day") or day
        if inspected and evidence_day not in window and evidence_day!=baseline:
            raise HTTPException(400,"Choose a date in this history or the comparison date.")
        for date in window:
            matched = current.keys() & days[date].keys()
            by_date = analyze({date:{q:days[date][q] for q in matched}},date,targets[:1],mode)
            series.append((date,len(matched),sum(include(u) for u,_ in by_date["pages"]),
                           len({url_key(r.url) for q in matched for r in current[q]["hits"][0] if include(url_key(r.url))})))
            if inspected:
                ranks = dict(by_date["pages"]).get(inspected,{})
                timeline.append((date,len(matched),len(ranks) if matched else None,min(ranks.values(),default=None)))
        ctx.update(brief_scope=snapshot_key(dataset,day,scope),prior_scope=snapshot_key(dataset,baseline,scope))
        ctx.update(page_series=series,page_history=timeline,evidence_day=evidence_day)
        visible = [p for p in pages if selection in ("All",p["change"])]
        ctx.update(page_rows=visible,cohort=selection,cohorts=choices,
                   page_counts=Counter(p["change"] for p in pages),page_total=len(pages))
    if report=="organic-rankings" and section=="positions" and params.get("band"):
        band = params["band"]
        if band not in {str(lo) for lo,hi in bands}:
            raise HTTPException(400,"Unknown rank range.")
        state["band"]=band
        own = [s for s in own if int(band)<=s["ranks"][0]<=dict(bands)[int(band)]]
    if report=="organic-rankings" and section=="competitors":
        model["competitors"] = competitor_rows(model,targets[0],mode,params,state)
        ctx.update(competitors=model["competitors"])
        points = {}
        for host,n,shared in model["competitors"]:
            points.setdefault((n,shared),[]).append(host)
        ctx["plot"] = [(n,shared,hosts) for (n,shared),hosts in list(points.items())[:30]]

    distribution = [(lo,min(hi,scope[-1]),sum(lo<=s["ranks"][0]<=hi for s in own))
                    for lo,hi in bands if lo<=scope[-1]]
    ctx.update(positions=own, distribution=distribution, slots=sum(len(s["hits"][0]) for s in model["samples"]))
    url = params.get("inspect")
    if url:
        if report=="top-pages":
            historic = analyze({evidence_day:days[evidence_day]},evidence_day,targets[:1],mode,term,topic=topic)
            related = [(s,r) for s in historic["samples"] for r in s["hits"][0] if url_key(r.url)==url and include(url)]
        else:
            related = [(s,r) for s in model["samples"] for hit in s["hits"] for r in hit if url_key(r.url)==url]
        if not related:
            raise HTTPException(404,"Page outside these observations.")
        if report=="top-pages" and baseline:
            contests = list(page_contests(current,previous,url))
            ctx.update(contests=contests,paired_pages=sum(r["label"]!="Unpaired" for r in contests))
            if params.get("page_contests"):
                return table_export("page-competitors",["Corpus","Engine","Market","Language","Device","Depth",
                    "Target","Mode","Page","Query","Change","Date UTC","Capture","Rank",
                    "Other target rank","Other target URL","Outside rank","Outside URL"],
                    ([dataset,*scope,targets[0],mode,url,r["query"],r["label"],date,obs["capture"],obs["rank"],
                      *(obs["inside"] or ("","")),*(obs["outside"] or ("",""))]
                     for r in contests for date,obs in ((baseline,r["old"]),(day,r["now"]))))
        ctx.update(inspect=url, related=related, crawl=crawl_evidence(url,runs,detail,artifact))
    view_key = [project,report,dataset,key,mode,targets[0],section]
    ctx["report_view"] = dict(key=sha256(json.dumps(view_key).encode()).hexdigest(),
        target=targets[0],effective_market=scope[1],period=day,source=dataset)
    if report=="top-pages" and url and params.get("timeline"):
        return table_export("page-history",["Corpus","Engine","Market","Language","Device","Depth","Target",
            "Page","Reference date","Observation date","Shared searches","Ranking searches","Best position"],
            ([dataset,*scope,targets[0],url,day,date,common,n,rank] for date,common,n,rank in timeline))
    if params.get("download") and url:
        return table_export("page-evidence",["Corpus","Capture","Observed","Query","Page","Position","Title"],
                            ([dataset,s["capture"].id,s["capture"].observed_at.isoformat(),s["query"],r.url,r.rank,r.title]
                             for s,r in related))
    if params.get("download"):
        if report=="organic-rankings" and section=="features":
            return table_export("target-features",["Corpus","Date UTC","Engine","Market","Language","Device","Depth",
                "Target","Mode","Query","Capture","Feature slot","Title","Feature URL","Best organic","Result ID",
                "Matched alias","Catalog","Reported volume","Intent"],
                ([dataset,day,*scope,targets[0],mode,s["query"],s["capture"].id,r.rank,r.title,r.url,
                  s["ranks"][0],r.id,s["alias"],state.get("metrics"),s.get("metric",{}).get("volume"),
                  s.get("metric",{}).get("intent")] for s,r in feature_hits))
        if report == "organic-rankings" and section == "changes":
            return table_export("position-changes",
                ["Corpus", "Engine", "Market", "Language", "Device", "Depth", "Mode", "Target",
                 "Query", "Previous UTC", "Date UTC", "Previous capture", "Capture", "Previous position",
                 "Position", "Change", "Places gained", "Previous URL", "URL", "Ranking URL changed"],
                ([dataset, *scope, mode, targets[0], row["query"], baseline, day,
                  row["previous"]["capture"].id, row["capture"].id, row["previous"]["ranks"][0],
                  row["ranks"][0], row["movement"], row["delta"],
                  next((r.url for r in row["previous"]["hits"][0]), None),
                  next((r.url for r in row["hits"][0]), None),row["switched"] if row["delta"] is not None else None] for row in selected_changes))
        if report=="top-pages":
            return table_export(report,["Corpus","Engine","Market","Language","Device","Depth","Mode","Target",
                "Previous UTC","Date UTC","Common queries","Page","Current keywords","Best position",
                "Previous paired","Current paired","Delta","Cohort","Added queries","Lost queries"],
                ([dataset,*scope,mode,targets[0],baseline,day,ctx["common"],p["url"],p["total"],p["best"],
                  p["before"] if p["delta"] is not None else None,p["after"] if p["delta"] is not None else None,
                  p["delta"],p["change"]," | ".join(p["gained"])," | ".join(p["lost"])] for p in visible))
        selected = model["gap_rows"] if report=="keyword-gap" else own
        if report=="compare-domains":
            selected = model["samples"]
        if report=="organic-rankings" and section=="competitors":
            return table_export(report,["Corpus","Date UTC","Engine","Market","Language","Device","Depth",
                                "Mode","Target","Host","Queries","Shared","Union","Grouping","Overlap percent"],
                                ([dataset,day,*scope,mode,targets[0],*row,len(own)+row[1]-row[2],state["grouping"],
                                  round(100*row[2]/(len(own)+row[1]-row[2]),2)] for row in model["competitors"]))
        extra_fields = ["Catalog","Provider","Metric status","Catalog row","Reported volume","Intent"] if state.get("metrics") else []
        brand_fields = ["Matched alias","Brand rules"] if aliases else []
        export_targets = targets[:1] if report=="organic-rankings" else targets
        def values(sample):
            if not extra_fields:
                return []
            metric = sample["metric"]
            return [state["metrics"],catalogs[state["metrics"]],sample["metric_status"],metric.get("row"),
                    metric.get("volume"),metric.get("intent")]
        return table_export(report,["Corpus","Date UTC","Engine","Market","Language","Device","Depth",
                            "Mode","Peer mode","Query","Capture","Target","Organic rank","URL","Segment",*extra_fields,*brand_fields],
                            ([dataset,day,*scope,mode,match_mode,s["query"],s["capture"].id,name,
                              r.rank if r else None,r.url if r else None,", ".join(s["labels"]),*values(s),*([s["alias"],state["aliases"]] if aliases else [])]
                             for s in selected for name,match_mode,hit in zip(export_targets,target_modes,s["hits"])
                             for r in hit or [None]))
    return show()
