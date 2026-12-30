"""Latest project evidence for Dashboard. Keep independently dated samples separate."""
import json
from urllib.parse import urlsplit

from fastapi import HTTPException

from seo_analysis.core import tools
from seo_analysis.research.competitive import analyze, target
from seo_analysis.research.links import site, normalize
from seo_analysis.research.observation_bundle import BUNDLE_TOOL, BUNDLE_FILE, ObservationBundle
from seo_analysis.research.panels import AI_TOOL, AI_FILE, answers_model, scopes_for
from seo_analysis.storage.keyword_store import KeywordStore
from seo_analysis.ui.audit_workspace import saved_audit


def ranking_summary(bundle, website, selected=""):
    groups, scopes, excluded = scopes_for(bundle)
    if not scopes:
        return None
    if selected and selected not in scopes:
        raise ValueError("Unavailable ranking scope.")
    key = selected or max(scopes, key=lambda k: (max(groups[scopes[k]]),
              len(groups[scopes[k]][max(groups[scopes[k]])]), scopes[k][-1]))
    scope = scopes[key]
    day = max(groups[scope])
    raw = website or bundle.target
    host = target(urlsplit(raw if "://" in raw else "//"+raw).hostname or "", "domain")
    sample = groups[scope][day]
    result = analyze({day: sample}, day, [host], "domain")
    ranked = sorted(result["gap_rows"], key=lambda row: row["ranks"][0])
    return dict(host=host, choices=scopes, scope=key, market=scope[1], language=scope[2], engine=scope[0],
                device=scope[3], depth=scope[4], day=day, terms=len(ranked), total=len(sample),
                top=ranked[:5], excluded=sum(excluded.values()))


def overview(history, project, detail, artifact, ranking_scope=""):
    targets = history.targets(project)
    website = targets[0]["url"] if targets else ""
    store = KeywordStore(history)
    campaigns = store.campaigns(project)
    for campaign in campaigns[:3]:
        campaign["terms"] = len(store.tracked(project, campaign["name"]))
    summary = dict(website=website, campaigns=campaigns[:3], campaign_count=len(campaigns),
                   audit=None, health=None, ranking=None, links=None, ai=None, unavailable=[])
    # Inspect manifests only until we have the newest non-archived input per tool.
    latest = {}
    for run in history.list_runs(project,archived=False):
        tool = run["tool"]
        if tool not in (BUNDLE_TOOL, AI_TOOL, tools.AUDIT.id, tools.IMPORT.id) or tool in latest:
            continue
        if run["status"] not in ("succeeded","partial"):
            continue
        if tool==tools.IMPORT.id and detail(run["id"])["manifest"]["parameters"].get("kind")!="backlinks":
            continue
        latest[tool] = run
        if len(latest)==4:
            break

    for tool,run in latest.items():
        rid = run["id"]
        try:
            data = detail(rid)
            if tool==tools.AUDIT.id:
                audit = saved_audit(run,data,artifact)
                if audit["rules"] is not None:
                    from seo_analysis.ui.audit_studio import choices, evidence, summarize
                    from seo_analysis.ui.audit_read import load_audit
                    from seo_analysis.research.audit_analysis import analyze
                    excluded,_=choices(history,project)
                    summarize(audit,analyze(load_audit(data["directory"],data["manifest"]),
                                            evidence(data,artifact),excluded=excluded))
                summary["audit"] = audit
                summary["health"] = audit["health"]
            elif tool==BUNDLE_TOOL:
                bundle = ObservationBundle.model_validate_json(artifact(data,BUNDLE_FILE).read_bytes())
                ranking = ranking_summary(bundle,website,ranking_scope)
                if ranking:
                    summary["ranking"] = dict(ranking,id=rid)
                else:
                    summary["unavailable"].append("No complete rankings with verified market and device")
            elif tool==AI_TOOL:
                rows = json.loads(artifact(data,AI_FILE).read_text("utf8"))
                sample = answers_model(rows, {})
                summary["ai"] = dict(id=rid, imported=run['started'][:10], total=sample["total"], domains=len(sample["citations"]),
                                     platforms=len(sample["options"]["platform"]))
            elif website:
                domain = site(website)
                rows = json.loads(artifact(data,"dataset.json").read_text("utf8"))["rows"]
                links, skipped = normalize(rows)
                inbound = [r for r in links if r["dest"]==domain]
                summary["links"] = dict(id=rid, target=domain, skipped=skipped,
                    day=data["manifest"]["parameters"].get("observed"),
                    domains=len({r["ref"] for r in inbound}),
                    pairs=len({(r["src"],r["dst"]) for r in inbound}))
        except (ValueError, KeyError, OSError, HTTPException):
            summary["unavailable"].append(f"Unavailable source: {tool}")
    return summary
