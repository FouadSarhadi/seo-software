"""Join an owned query to independent, dated samples only on explicit request."""
from hashlib import sha256
import json

from fastapi import HTTPException

from seo_analysis.core import tools
from seo_analysis.core.urls import url_key
from seo_analysis.research.competitive import index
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


def inspect_samples(history, project, detail, artifact, page, query, start, end):
    rankings = []
    audits = []
    skipped = 0
    counts = {BUNDLE_TOOL:0, tools.AUDIT.id:0}
    for run in history.list_runs(project, archived=False):
        tool = run["tool"]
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
        except (HTTPException, OSError, ValueError, KeyError):
            skipped += 1
    rankings.sort(key=lambda row:row["day"],reverse=True)
    return dict(rankings=rankings,audits=audits,skipped=skipped)
