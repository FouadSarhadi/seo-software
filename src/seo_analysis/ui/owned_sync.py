"""Incremental owned-search collection. Each daily slice is a recoverable ToolRunner run."""
from datetime import date, datetime, timedelta, timezone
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


def months_before(day, count):
    from calendar import monthrange
    year, month = divmod(day.year * 12 + day.month - 1 - count, 12)
    return date(year, month + 1, min(day.day, monthrange(year, month + 1)[1]))


def validate_period(service, first, last, today):
    if first > last or last > today:
        raise ValueError("Choose an ordered date range ending no later than today.")
    if service == "gsc":
        if first <= months_before(last, 24):
            raise ValueError("Choose up to 24 calendar months of Search Console history.")
    elif (last-first).days >= 90:
        raise ValueError("Choose 1–90 days ending no later than today.")


def reporting_end(now=None):
    """Use a stable UTC cutoff, leaving at least three full Pacific dates for final data."""
    return (now or datetime.now(timezone.utc)).astimezone(timezone.utc).date()-timedelta(days=4)


def read_daily(workspace, rid, *, service, prop, day, request):
    root = workspace.runs_dir
    directory = root / rid
    path = directory / "dataset.json"
    if root.is_symlink() or root.is_junction() or directory.is_symlink() or directory.is_junction() or path.is_symlink():
        raise ValueError("Invalid daily storage directory.")
    data = json.loads(path.read_text("utf8"))
    meta = data["source"]
    if (meta["kind"]!=service or meta["property"]!=prop or meta["period_start"]!=day
            or meta["observed"]!=day or any(r.get("date",day)!=day for r in data["rows"])):
        raise ValueError("The daily evidence changed. Run the update again.")
    if service=="gsc":
        if (tuple(meta["dimensions"])!=request.dimensions or meta["search_type"]!=request.search_type
                or meta["data_state"]!=request.data_state):
            raise ValueError("Unexpected Search Console scope.")
    elif (meta["stream_id"]!=request.stream_id or meta["landing_origin"].rstrip("/")!=request.origin.rstrip("/")
          or meta["channel"]!=("google / organic" if request.google_organic else request.channel)):
        raise ValueError("Unexpected Analytics scope.")
    return data


def collect(history, project, service, fields, progress):
    first, last = [date.fromisoformat(fields[k]) for k in ("start", "end")]
    validate_period(service, first, last, date.today())
    archive_before = months_before(reporting_end(), 16).isoformat()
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
    # Restrict lookup to this project's active daily runs, even in a large workspace.
    cache = {}
    retained = {}
    with history.transaction() as db:
        records = db.execute("""SELECT id,status,manifest FROM runs
            WHERE project=? AND tool=? AND archived=0 ORDER BY started DESC,rowid DESC""",(project,spec.id))
        for record in records:
            manifest = json.loads(record["manifest"])
            key = manifest["parameters"].get("workflow")
            if isinstance(key,str) and key.startswith("studio:"):
                # An incomplete recent attempt must not silently fall back to an older successful request.
                if record["status"] == "succeeded":
                    retained.setdefault(key, record["id"])
                cache.setdefault(key,record["id"] if record["status"]=="succeeded" else None)
    runner = ToolRunner(history.workspace)
    source = dict(property=prop, period_start=dates[0], observed=dates[-1], provider="Search Console" if gsc else "GA4",
                  timezone="America/Los_Angeles" if gsc else "", search_type="web", partitions=[], warnings=[])
    payload = dict(schema_version=1, source=source)
    def check_active():
        if progress.get("stop"):
            raise ValueError("Stopped. Repeat this window to reuse completed days.")
        if history.google_connection(project,service) != binding:
            raise ValueError("Property changed during collection. Restart with the new connection.")

    for profile, dims in profiles.items():
        rows = payload[profile] = []
        for day in dates:
            check_active()
            request = (SearchAnalyticsInput(day, day, dims) if gsc else
                       LandingPagesInput(day, day, fields.get("origin", "").strip(), fields.get("stream", "").strip(),
                                         "Organic Search" if channel == "organic" else "", google_organic=channel=="google"))
            key = "studio:" + json.dumps([prop, profile, vars(request)], sort_keys=True)
            local_only = gsc and day < archive_before
            rid = retained.get(key) if local_only else cache.get(key)
            data = None
            if rid and (local_only or not fields.get("refresh")) and date.fromisoformat(day)<=reporting_end():
                try:
                    data = read_daily(history.workspace,rid,service=service,prop=prop,day=day,request=request)
                    if data["source"].get("partial") or (profile=="daily" and not data["rows"]):
                        data = None
                except (ValueError,TypeError,KeyError,OSError,AttributeError):
                    data = None
            if data is None and local_only:
                source["warnings"].append("Outside Google's history, some daily records were not saved locally. Missing dates are unknown.")
                progress["completed"] += 1
                continue
            if data is None:
                run = runner.run(spec, request, project=project, workflow=key, log=lambda _: None)
                if run.status not in ("succeeded", "partial"):
                    raise ValueError(run.warnings[0] if run.warnings else "Google request failed.")
                rid = run.run_id
                if run.status == "partial":
                    source["warnings"].extend(run.warnings or ["Limited response from Google."])
                data = read_daily(history.workspace,rid,service=service,prop=prop,day=day,request=request)
            else:
                progress["reused"] += 1
            meta = data["source"]
            if not gsc:
                zone = meta.get("response_metadata", {}).get("timeZone", "")
                if source["timezone"] and zone != source["timezone"]:
                    raise ValueError("GA4 reporting time zone changed.")
                source.update(timezone=zone, channel=meta["channel"] or "All channels",
                              landing_origin=meta["landing_origin"], stream_id=meta["stream_id"])
            source["partitions"].append(dict(day=day, profile=profile, run=rid, hash=meta["sha256"]))
            rows.extend(dict(r, date=day, run=rid) for r in data["rows"])
            progress["completed"] += 1
    check_active()
    primary = payload["daily" if gsc else "landing"]
    if not primary:
        raise ValueError("No measurements returned. Your previous snapshot is still available.")
    if gsc:
        missing = sorted(set(dates) - {row["date"] for row in primary})
        if missing:
            source["warnings"].append(f"Missing property totals for {len(missing)} days.")
    source["partial"] = bool(source["warnings"])
    source["warnings"] = sorted(set(source["warnings"]))
    tool = TOOL if gsc else ANALYTICS
    identity = json.dumps([tool, project, [p["run"] for p in source["partitions"]]])
    if gsc and missing:
        # Keep older snapshots immutable when the same runs had no gap warning.
        identity += ":missing-totals"
    if gsc and dates[0] < archive_before:
        identity += ":archive:" + dates[0] + ":" + dates[-1]
    params = {k: source[k] for k in ("property","observed","period_start","partial")}
    if gsc:
        params["summary"] = metrics(primary)
        params["trend"] = window(payload)
    return publish(history, project, identity, tool, FILE, payload, params,
                   {k:len(payload[k]) for k in profiles})
