"""Atlas competitive report screens in Studio."""
from collections import Counter
from hashlib import sha256
import json
from urllib.parse import urlsplit

from fastapi import HTTPException

from seo_analysis.core.tools import AUDIT
from seo_analysis.core.urls import url_key
from seo_analysis.research.competitive import FILTERS, MODES, analyze, index, target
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


def competitive(params, context, render, history, load_bundle, detail, artifact, runs, link):
    report, project, datasets = context["report"], context["project"], context["datasets"]
    ctx = dict(context, reports=REPORTS, modes=MODES, filters=FILTERS)
    def show(**extra):
        return render("seo_report", **(ctx | extra))

    dataset = params.get("dataset") or (datasets[0]["id"] if datasets else "")
    if not dataset:
        if params.get("inspect") or params.get("download"):
            raise HTTPException(404,"No saved observations.")
        return show()
    if dataset not in {d["id"] for d in datasets}:
        raise HTTPException(404,"Unknown project corpus.")
    bundle = load_bundle(project,dataset)
    groups, excluded = index(bundle)
    scopes = {sha256(json.dumps(k).encode()).hexdigest()[:16]: k for k in sorted(groups)}
    ctx.update(dataset=dataset, bundle=bundle, scopes=scopes, excluded=excluded)
    if not scopes:
        return show()
    focus = params.get("focus_capture")
    if focus:
        match = next(((k,d) for k,s in scopes.items() for d,values in groups[s].items()
                      if any(c.id==focus for c in values.values())),None)
        if not match:
            return show(scopes={}, focus_error="This capture is incomplete, superseded or outside verified coverage.")
    key = match[0] if focus else params.get("scope") or max(
        scopes, key=lambda k: (max(groups[scopes[k]]), len(groups[scopes[k]][max(groups[scopes[k]])]), scopes[k][-1]))
    if key not in scopes:
        raise HTTPException(404,"Unknown measurement scope.")
    scope = scopes[key]
    days = groups[scope]
    day = match[1] if focus else params.get("day") or max(days)
    mode = params.get("mode","domain")
    websites = history.targets(project)
    default = websites[0]["url"] if websites else bundle.target
    try:
        fallback = urlsplit(default if "://" in default else "//"+default).hostname or ""
    except ValueError:
        fallback = ""
    primary = params.get("target",fallback).strip()
    rivals = params.get("rivals","").strip()
    term = params.get("q","").strip()
    section = params.get("section","overview")
    segment = params.get("segment","All") if report=="keyword-gap" else "All"
    topic = params.get("topic","")
    order = params.get("order","keyword")
    if order not in ("keyword","rank","opportunity"):
        raise HTTPException(400,"Unknown sort.")
    state = dict(order=order, project=project,dataset=dataset,scope=key,day=day,mode=mode,target=primary,
                 rivals=rivals,q=term,section=section,segment=segment,topic=topic)
    def href(dest=report, **changes):
        return link(dest, **(state | changes))
    ctx.update(state=state, scope=scope, days=sorted(days,reverse=True), go=href)
    try:
        targets = [target(t.strip(),mode) for t in [primary,*rivals.splitlines()] if t.strip()]
        if not primary or not targets or len(targets)>5 or len(set(targets))!=len(targets):
            raise ValueError("Choose one target and up to four distinct competitors.")
        model = analyze(days,day,targets,mode,term,segment,topic)
    except ValueError as exc:
        return show(error=str(exc))
    if order != "keyword":
        def sort_value(s):
            ranks = s["ranks"] if order=="rank" else s["ranks"][1:]
            return min((v for v in ranks if v),default=1001)
        for group in ("samples","gap_rows"):
            model[group].sort(key=sort_value)
    if report in ("organic-rankings", "domain-overview"):
        earlier = sorted((date for date in days if date < day), reverse=True)
        baseline = params.get("baseline") or next(iter(earlier), "")
        if baseline and baseline not in earlier:
            return show(error="Choose a comparison date before the selected date, or use Previous observation.",
                        earlier=earlier)
        previous = {}
        if baseline:
            before = analyze({baseline: days[baseline]}, baseline, targets, mode, term, topic=topic)
            previous = {row["query"]: row for row in before["samples"]}
        changes = []
        groups = ("All", "Improved", "Declined", "New", "Lost", "Unchanged")
        counts = Counter()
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
            counts[label] += 1
        counts["All"] = len(changes)
        movement = params.get("movement", "All") if section == "changes" else "All"
        if movement not in groups:
            raise HTTPException(400, "Unknown position filter.")
        if params.get("baseline"):
            state["baseline"] = baseline
        if movement != "All":
            state["movement"] = movement
        selected_changes = [row for row in changes if movement in ("All", row["movement"])]
        ctx.update(earlier=earlier, baseline=baseline, movement=movement, movements=groups,
                   changes=selected_changes, movement_counts=counts,
                   common=sum(bool(row["previous"]) for row in model["samples"]))
    totals = Counter(label for s in model["samples"] for label in s["labels"])
    totals["All"] = sum(any(s["ranks"]) for s in model["samples"])
    ctx.update(model, totals=totals, targets=targets, canonical=url_key,
               primary_host=targets[0] if mode in ("host","domain") else urlsplit(targets[0]).hostname)
    own = [s for s in model["samples"] if s["hits"][0]]
    bands = [(1,3),(4,10),(11,20),(21,50),(51,scope[-1])]
    distribution = [(lo,min(hi,scope[-1]),sum(lo<=s["ranks"][0]<=hi for s in own))
                    for lo,hi in bands if lo<=scope[-1]]
    ctx.update(positions=own, distribution=distribution, slots=sum(len(s["hits"][0]) for s in own))
    url = params.get("inspect")
    if url:
        related = [(s,r) for s in model["samples"] for hit in s["hits"] for r in hit if url_key(r.url)==url]
        if not related:
            raise HTTPException(404,"Page outside these observations.")
        ctx.update(inspect=url, related=related, crawl=crawl_evidence(url,runs,detail,artifact))
    if params.get("download") and url:
        return table_export("page-evidence",["Corpus","Capture","Observed","Query","Page","Position","Title"],
                            ([dataset,s["capture"].id,s["capture"].observed_at.isoformat(),s["query"],r.url,r.rank,r.title]
                             for s,r in related))
    if params.get("download"):
        if report == "organic-rankings" and section == "changes":
            return table_export("position-changes",
                ["Corpus", "Engine", "Market", "Language", "Device", "Depth", "Mode", "Target",
                 "Query", "Previous UTC", "Date UTC", "Previous capture", "Capture", "Previous position",
                 "Position", "Change", "Places gained", "Previous URL", "URL"],
                ([dataset, *scope, mode, targets[0], row["query"], baseline, day,
                  row["previous"]["capture"].id, row["capture"].id, row["previous"]["ranks"][0],
                  row["ranks"][0], row["movement"], row["delta"],
                  next((r.url for r in row["previous"]["hits"][0]), None),
                  next((r.url for r in row["hits"][0]), None)] for row in selected_changes))
        selected = model["gap_rows"] if report=="keyword-gap" else own
        if report=="compare-domains":
            selected = model["samples"]
        if report=="organic-rankings" and section=="competitors":
            return table_export(report,["Corpus","Date UTC","Engine","Market","Language","Device","Depth",
                                "Mode","Target","Host","Queries","Shared"],
                                ([dataset,day,*scope,mode,targets[0],*row] for row in model["competitors"]))
        return table_export(report,["Corpus","Date UTC","Engine","Market","Language","Device","Depth",
                            "Mode","Query","Capture","Target","Organic rank","URL","Segment"],
                            ([dataset,day,*scope,mode,s["query"],s["capture"].id,name,
                              r.rank if r else None,r.url if r else None,", ".join(s["labels"])]
                             for s in selected for name,hit in zip(targets,s["hits"])
                             for r in hit or [None]))
    return show()
