"""Project audit summaries over the existing saved-run and evidence model."""
from urllib.parse import urlencode

from fastapi import HTTPException

from seo_analysis.ui.audit_read import load_audit

THEMES = (
    ("Crawlability and HTTP", ("crawl.", "seo.noindex", "seo.redirect")),
    ("Metadata and canonicals", ("seo.missing-", "seo.multiple-h1", "seo.canonical")),
    ("Content and extraction", ("content.",)),
)
SNAPSHOT_CHECKS = (
    ("Internal links", "links"), ("Hreflang", "hreflang"),
    ("Structured data", "schema"), ("Assets and mixed content", "assets"),
)


def audit_page_url(run_id, **filters):
    return f"/runs/{run_id}?" + urlencode({"tab": "pages", **filters})


def audit_scope(manifest):
    target = manifest.get("parameters") or {}
    return (target.get("source") or target.get("sitemap") or "", target.get("kind"), target.get("link_crawl"))


def saved_audit(run, data, artifact_path):
    manifest = data["manifest"]
    artifacts = manifest.get("artifacts", [])
    counts = manifest.get("counts") or {}
    target = manifest.get("parameters") or {}
    scope = audit_scope(manifest)
    summary = {
        "id": run["id"], "site": scope[0], "status": run["status"], "started": run["started"],
        "discovered": counts.get("discovered"), "limit": target.get("limit"),
        "scope": scope, "health": None, "limited": False,
        "warnings": manifest.get("warnings", []), "observed": None, "rules": None,
        "affected": None, "findings": None, "unassessed": None,
    }
    if "snapshot.jsonl" not in artifacts:
        return summary
    try:
        artifact_path(data, "snapshot.jsonl")
        if "findings.json" in artifacts:
            artifact_path(data, "findings.json")
        audit = load_audit(data["directory"], manifest)
    except (OSError, ValueError, HTTPException):
        return summary
    distinct_urls = {page.url for page in audit.pages}
    summary["observed"] = len(audit.pages)
    if isinstance(summary["discovered"], int):
        summary["unassessed"] = max(0, summary["discovered"] - len(distinct_urls))
    if "findings.json" in artifacts:
        limited = bool(summary["unassessed"] or run["status"] != "succeeded"
                       or (summary["limit"] and len(audit.pages) >= summary["limit"]))
        summary.update(limited=limited, errors=sum(f.category == "error" for f in audit.findings),
                       warnings_count=sum(f.category == "warning" for f in audit.findings),
                       rules=audit.rules(), findings=len(audit.findings),
                       affected=len({page.url for page in audit.pages if page.rules}))
        if distinct_urls and (not limited or summary["affected"]):
            summary["health"] = round(100*(1-summary["affected"]/len(distinct_urls)), 1)
    return summary


def audit_workspace(runs, selected_id, tab, rule, project, detail, artifact_path):
    by_id = {run["id"]: run for run in runs}
    if selected_id and selected_id not in by_id:
        raise HTTPException(404, "Audit unavailable for this project.")
    if not runs:
        return {}
    chosen = by_id[selected_id] if selected_id else runs[0]
    selected = saved_audit(chosen, detail(chosen["id"]), artifact_path)
    rule_groups = selected["rules"] or []
    themes = []
    remaining = list(rule_groups)
    for label, prefixes in THEMES:
        matches = [item for item in remaining if item["rule"].startswith(prefixes)]
        if matches:
            themes.append((label, matches))
            remaining = [item for item in remaining if item not in matches]
    if remaining:
        themes.append(("Other findings", remaining))
    result = {"selected_audit": selected, "themes": themes, "snapshot_checks": SNAPSHOT_CHECKS}
    if tab != "progress":
        return result

    timeline = []
    for item in runs:
        if not selected["site"]:
            break
        if item["id"] == selected["id"]:
            timeline.append(selected)
        else:
            data = detail(item["id"])
            if audit_scope(data["manifest"]) == selected["scope"]:
                timeline.append(saved_audit(item, data, artifact_path))
        if len(timeline) == 12:
            break
    timeline.reverse()
    available_rules = sorted({row["rule"] for summary in timeline for row in summary["rules"] or []})
    if rule and rule not in available_rules:
        raise HTTPException(404, "Unknown rule in this audit history.")
    for summary in timeline:
        rules = summary["rules"]
        value = (next((row["urls"] for row in rules if row["rule"] == rule), 0)
                 if rules is not None and rule else summary["affected"])
        summary["value"] = value

    measured = [summary for summary in timeline if summary["rules"] is not None]
    compare_href = ""
    if len(measured) >= 2:
        compare_href = "/compare?" + urlencode({"project": project,
                                                "before": measured[-2]["id"], "after": measured[-1]["id"]})
    result.update(timeline=timeline, progress_rules=available_rules, progress_rule=rule,
                  progress_peak=max([1] + [summary["value"] or 0 for summary in timeline]),
                  compare_href=compare_href)
    return result
