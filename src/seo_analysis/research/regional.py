"""Combine reviewed search sessions without inventing rankings or observation dates."""
from datetime import date, datetime, timedelta, timezone

from seo_analysis.research.discovery import key


def extend_search(data, previous=None):
    """Keep one reviewed block per normalized query. A retry replaces just that block."""
    src = data["source"]
    timestamp = src["captured"]
    for note in data["review"]:
        note["captured"] = timestamp
    for row in data["rows"]:
        row["captured"] = timestamp
    if previous:
        old = previous["source"]
        changed = {key(n["query"]) for n in data["review"]}
        carried = [dict(n, captured=n.get("captured", old["captured"]))
                   for n in previous["review"] if key(n["query"]) not in changed]
        retained = [dict(r, captured=r.get("captured", old["captured"]))
                    for r in previous["rows"] if key(r["parent"]) not in changed]
        data["review"].extend(carried)
        data["rows"].extend(retained)
        src["reused"] = len(carried)
    if len(data["rows"]) > 5000:
        raise ValueError("This panel exceeds 5,000 related rows. Start a separate session.")
    for n, row in enumerate(data["rows"], 2):
        row["row"] = n
    src.update(root=(previous["source"].get("root") or previous["rows"][0]["parent"])
               if previous else data["rows"][0]["parent"],
               first_capture=min((n["captured"] for n in data["review"]),key=datetime.fromisoformat),
               blocks=len(data["review"]),
               gaps=sum(n["state"] not in ("observed","empty") for n in data["review"]),
               incomplete=sum(n["status"]!="complete" for n in data["review"]))


def history_options(sources, market="", language="", device="", *, now=None):
    """Rank by observation time rather than import order. Unknown scope cannot satisfy a filter."""
    now = now or datetime.now(timezone.utc)
    rows = []
    for rid, meta in sources.items():
        if any(want and str(meta.get(k) or "").casefold()!=want.casefold()
               for k,want in (("market",market),("language",language),("device",device))):
            continue
        try:
            when = (datetime.fromisoformat(meta["captured"]).astimezone(timezone.utc)
                    if meta.get("captured") else
                    datetime.combine(date.fromisoformat(meta["observed"]),datetime.min.time(),timezone.utc))
            first = datetime.fromisoformat(meta["first_capture"]).astimezone(timezone.utc) if meta.get("first_capture") else when
        except (ValueError,KeyError,TypeError,OverflowError):
            continue
        if when.date()>now.date():
            continue
        label = "Historical" if now-first>timedelta(days=1) else "Recent"
        if not meta.get("captured"):
            label = "Dated import"
        rows.append((when, rid, dict(meta,age_label=label)))
    rows.sort(key=lambda r:r[0],reverse=True)
    return {rid:meta for _,rid,meta in rows}
