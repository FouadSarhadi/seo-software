"""Join an owned query to independent, dated samples only on explicit request."""
from datetime import date, datetime
from hashlib import sha256
import re
import json

from fastapi import HTTPException

from seo_analysis.core import tools
from seo_analysis.core.urls import url_key
from seo_analysis.research.competitive import index
from seo_analysis.research.owned import delta
from seo_analysis.ui.audit_workspace import audit_scope
from seo_analysis.ui.site_audit import changes
from seo_analysis.research.observation_bundle import BUNDLE_FILE, BUNDLE_TOOL, ObservationBundle
from seo_analysis.ui.audit_read import load_audit
from seo_analysis.ui.seo_reports import report_url


def query_case(view, source, page, query):
    row = next((r for r in view["rows"] if r["name"] == query), None)
    if not source or not page or row is None:
        raise HTTPException(404, "Choose a query reported for this landing page and period.")
    return dict(rule=review_key(view,source,page,query), row=row, page=page, query=query)


def review_key(view,source,page,query):
    identity = [source, view["start"], view["end"], page, query]
    return "search.review." + sha256(json.dumps(identity).encode()).hexdigest()


def inspect_samples(history, project, detail, artifact, page, query, start, end, *, audit_only=False):
    rankings = []
    audits = []
    skipped = 0
    counts = {BUNDLE_TOOL:0, tools.AUDIT.id:0}
    for run in history.list_runs(project, archived=False):
        tool = run["tool"]
        if audit_only and tool != tools.AUDIT.id:
            continue
        if tool not in counts or run["status"] not in ("succeeded","partial") or counts[tool]>=5:
            continue
        counts[tool] += 1
        rid = run["id"]
        try:
            data = detail(rid)
            if tool == BUNDLE_TOOL:
                bundle = ObservationBundle.model_validate_json(artifact(data,BUNDLE_FILE).read_bytes())
                grouped,_ = index(bundle)
                for scope,days in grouped.items():
                    for day,terms in days.items():
                        if query not in terms or not start<=day<=end:
                            continue
                        capture = terms[query]
                        hits = [r.rank for r in capture.results if r.kind=="organic"
                                and url_key(r.url)==url_key(page)]
                        rankings.append(dict(day=day,scope=scope,rank=min(hits,default=None),
                            url=report_url("keyword-overview",project=project,dataset=rid,capture=capture.id)))
            else:
                for name in ("snapshot.jsonl","findings.json"):
                    artifact(data,name)
                audit = load_audit(data["directory"],data["manifest"])
                match = next((p for p in audit.pages if p.url==page),None)
                if match:
                    audits.append(dict(run=rid,date=run["started"][:10],status=match.fetch_state,
                       rules=sorted(match.rules),url=report_url("site-audit",project=project,audit=rid,url=page)))
            if audit_only and audits:
                break
        except (HTTPException, OSError, ValueError, KeyError):
            skipped += 1
    rankings.sort(key=lambda row:row["day"],reverse=True)
    return dict(rankings=rankings,audits=audits,skipped=skipped)


def saved_reviews(tasks, sources):
    """Old tasks have only a note. Verify recovered dates against the immutable row key."""
    for task in tasks:
        if not task["rule"].startswith("search.review."):
            continue
        context = json.loads(task.get("review_context") or "{}")
        if not context:
            match = re.search(r" / (\d{4}-\d\d-\d\d) to (\d{4}-\d\d-\d\d) / Click change ",task["note"])
            if match:
                context = dict(start=match[1],end=match[2])
        source = task["baseline_run"]
        link = ""
        if (source in sources and context and
                review_key(context,source,task["page_key"],task["title"])==task["rule"]):
            link = report_url("organic-traffic-insights",project=task["project"],source=source,
                ga4_source="off",landing_page=task["page_key"],investigate=task["title"],
                start=context["start"],end=context["end"])+"#investigation"
        yield dict(task=task,link=link)


def later_search(case, view, data):
    """Compare equally long, disjoint dated windows. Never substitute absent query rows."""
    meta, later = view["meta"], data["source"]
    for key in ("property","timezone","search_type"):
        if not meta.get(key) or later.get(key)!=meta[key]:
            return dict(reason="Property, time zone or search type does not match.")
    if any(m.get("partial") or m.get("capped") for m in (meta,later)):
        return dict(reason="A snapshot has partial coverage.")
    try:
        last = date.fromisoformat(later["observed"])
        width = date.fromisoformat(view["end"])-date.fromisoformat(view["start"])
        first = last-width
        if first<=date.fromisoformat(view["end"]) or first<date.fromisoformat(later["period_start"]):
            return dict(reason="Choose a later snapshot with a full non-overlapping period.")
    except (ValueError,TypeError,KeyError,OverflowError):
        return dict(reason="The later snapshot needs valid dates.")
    rows = [r for r in data.get("pairs",[]) if r.get("url")==case["page"]
            and r.get("query")==case["query"] and first.isoformat()<=r.get("date","")<=last.isoformat()]
    before = case["row"]["evidence"]
    difference = delta(rows,before,width.days+1,False)
    if difference is None:
        return dict(reason="Both periods need a reported click count for this page and query every day.")
    return dict(start=first,end=last,previous=sum(r["clicks"] for r in before),
                current=sum(r["clicks"] for r in rows),change=difference)


def subsequent_audit(history, project, task, detail, artifact):
    context = json.loads(task.get("review_context") or "{}")
    base = context.get("audit")
    if not base:
        return dict(reason="No page audit was recorded when the action was saved.")
    runs = [r for r in history.list_runs(project,archived=False) if r["tool"]==tools.AUDIT.id
            and r["status"] in ("succeeded","partial")]
    position = next((i for i,r in enumerate(runs) if r["id"]==base),None)
    if position is None:
        return dict(reason="The original crawl is no longer available.")
    def load(data):
        for name in ("snapshot.jsonl","findings.json"):
            artifact(data,name)
        return load_audit(data["directory"],data["manifest"])
    try:
        old = detail(base)
        for run in runs[:position]:
            if datetime.fromisoformat(run["started"])<=datetime.fromisoformat(task["created_at"]):
                continue
            new = detail(run["id"])
            if audit_scope(new["manifest"])!=audit_scope(old["manifest"]):
                continue
            before, after = load(old),load(new)
            page = task["page_key"]
            for label,audit in (("original",before),("latest comparable",after)):
                point = next((p for p in audit.pages if p.url==page),None)
                if (not point or point.status!=200 or point.fetch_state!="ok" or point.redirect_to
                        or any(rule.startswith("crawl.") for rule in point.rules)):
                    return dict(reason=f"The {label} crawl did not fully observe this page.")
            rules = [(rule,status) for url,rule,status in changes(before,after) if url==page]
            return dict(rules=rules,started=run["started"],base=runs[position]["started"],
                        link=report_url("site-audit",project=project,audit=run["id"],base=base,section="compare"))
    except (ValueError,HTTPException,OSError,KeyError):
        return dict(reason="The saved crawl evidence could not be opened.")
    return dict(reason="Run a comparable crawl after saving the action.")
