"""Incremental owned-search collection. Each daily slice is a recoverable ToolRunner run."""
from datetime import date, timedelta
import json

from seo_analysis.app.runner import ToolRunner
from seo_analysis.connectors.ga4 import LandingPagesInput
from seo_analysis.connectors.search_console import SearchAnalyticsInput
from seo_analysis.core import tools
from seo_analysis.research.performance import metrics
from seo_analysis.research.owned import window
from seo_analysis.ui.dashboard import FILE, TOOL
from seo_analysis.ui.seo_reports import publish

ANALYTICS = "studio.analytics"
PROFILES = {"daily": ("date",), "pages": ("date", "page"), "queries": ("date", "query"),
            "pairs": ("date", "page", "query")}


def collect(history, project, service, fields, progress):
    first, last = [date.fromisoformat(fields[k]) for k in ("start", "end")]
    if first > last or (last-first).days >= 90 or last > date.today():
        raise ValueError("Choose 1–90 days ending no later than today.")
    binding = history.google_connection(project, service)
    if not binding or binding["property_id"] != fields.get("binding"):
        raise ValueError("Connection changed. Refresh and select the property again.")
    prop = binding["property_id"]
    gsc = service == "gsc"
    spec = tools.SEARCH_ANALYTICS if gsc else tools.GA4_LANDING_PAGES
    profiles = PROFILES if gsc else {"landing": ()}
    channel = fields.get("channel", "google")
    if channel not in ("google", "organic", "all"):
        raise ValueError("Choose a valid session scope.")
    dates = [(first+timedelta(days=i)).isoformat() for i in range((last-first).days+1)]
    progress.update(total=len(profiles)*len(dates), completed=0, reused=0)
    history_runs = history.runs_with_artifact("dataset.json")
    cache = {}
    for r in history_runs:
        key = r["parameters"].get("workflow")
        if (r["tool_id"] == spec.id and r.get("project") == project and not r["archived"]
                and r["status"] == "succeeded" and isinstance(key, str)):
            cache.setdefault(key, r["run_id"])
    runner = ToolRunner(history.workspace)
    source = dict(property=prop, period_start=dates[0], observed=dates[-1], provider="Search Console" if gsc else "GA4",
                  timezone="America/Los_Angeles" if gsc else "", search_type="web", partitions=[], warnings=[])
    payload = dict(schema_version=1, source=source)
    for profile, dims in profiles.items():
        rows = payload[profile] = []
        for day in dates:
            if progress.get("stop"):
                raise ValueError("Stopped. Repeat this window to reuse completed days.")
            request = (SearchAnalyticsInput(day, day, dims) if gsc else
                       LandingPagesInput(day, day, fields.get("origin", "").strip(), fields.get("stream", "").strip(),
                                         "Organic Search" if channel == "organic" else "", google_organic=channel=="google"))
            key = "studio:" + json.dumps([prop, profile, vars(request)], sort_keys=True)
            rid = cache.get(key)
            if not rid or fields.get("refresh") or (date.today()-date.fromisoformat(day)).days < 4:
                run = runner.run(spec, request, project=project, workflow=key, log=lambda _: None)
                if run.status not in ("succeeded", "partial"):
                    raise ValueError(run.warnings[0] if run.warnings else "Google request failed.")
                rid = run.run_id
                if run.status == "partial":
                    source["warnings"].extend(run.warnings)
            else:
                progress["reused"] += 1
            data = json.loads((history.workspace.runs_dir / rid / "dataset.json").read_text("utf8"))
            meta = data["source"]
            if meta["property"] != prop or history.google_connection(project, service) != binding:
                raise ValueError("Property changed during collection. Restart with the new connection.")
            if not gsc:
                zone = meta.get("response_metadata", {}).get("timeZone", "")
                if source["timezone"] and zone != source["timezone"]:
                    raise ValueError("GA4 reporting time zone changed.")
                source.update(timezone=zone, channel=meta["channel"] or "All channels",
                              landing_origin=meta["landing_origin"], stream_id=meta["stream_id"])
            if any(r.get("date", day) != day for r in data["rows"]):
                raise ValueError("Unexpected date in daily response.")
            source["partitions"].append(dict(day=day, profile=profile, run=rid, hash=meta["sha256"]))
            rows.extend(dict(r, date=day, run=rid) for r in data["rows"])
            progress["completed"] += 1
    primary = payload["daily" if gsc else "landing"]
    if not primary:
        raise ValueError("No measurements returned. Your previous snapshot is still available.")
    source["partial"] = bool(source["warnings"])
    source["warnings"] = sorted(set(source["warnings"]))
    tool = TOOL if gsc else ANALYTICS
    identity = json.dumps([tool, project, [p["run"] for p in source["partitions"]]])
    params = {k: source[k] for k in ("property","observed","period_start","partial")}
    if gsc:
        params["summary"] = metrics(primary)
        params["trend"] = window(payload)
    return publish(history, project, identity, tool, FILE, payload, params,
                   {k:len(payload[k]) for k in profiles})
