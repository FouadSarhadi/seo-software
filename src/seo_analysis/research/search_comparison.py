"""Compare saved Google results without making provider requests."""
from datetime import timezone
from seo_analysis.core.urls import url_key


def compare_samples(current, datasets):
    if (current.status != "complete" or current.effective_market != current.requested_market
            or not current.language or current.device == "unknown"):
        return []
    def scope(c):
        return (c.query, c.engine.casefold(), c.effective_market, (c.language or "").casefold(),
                c.device, c.observed_at.astimezone(timezone.utc).date())
    def slots(c, depth):
        return {r.rank: url_key(r.url) for r in c.results if r.kind == "organic" and r.rank <= depth}
    matches = []
    for rid, bundle in datasets:
        for other in bundle.captures:
            if (other.status != "complete" or other.requested_market != other.effective_market
                    or scope(other) != scope(current)):
                continue
            depth = min(current.depth, other.depth)
            left, right = slots(current, depth), slots(other, depth)
            if len(left) != depth or len(right) != depth:
                continue
            matches.append(dict(dataset=rid, capture=other.id, collector=bundle.collector,
                                time=other.observed_at.isoformat(), depth=depth,
                                overlap=len(set(left.values()) & set(right.values())),
                                agree=sum(left[k] == right[k] for k in left),
                                seconds=int(abs((current.observed_at-other.observed_at).total_seconds()))))
    return sorted(matches, key=lambda row: row["seconds"])


def feature_history(current, source, datasets):
    """Keep distinct captures. Missing feature rows do not prove SERP absence."""
    def scope(c):
        return (c.query, c.engine.casefold(), c.requested_market, (c.language or "").casefold(),
                c.device, c.depth)

    if (current.status != "complete" or current.requested_market != current.effective_market
            or not current.language or current.device == "unknown"):
        return []
    history = []
    for rid, bundle in datasets:
        if (bundle.collector, bundle.collector_version) != (source.collector, source.collector_version):
            continue
        for c in bundle.captures:
            if c.status != "complete" or c.requested_market != c.effective_market or scope(c) != scope(current):
                continue
            features = sorted((r for r in c.results if r.kind=="feature"), key=lambda r:r.rank)
            history.append(dict(dataset=rid, capture=c.id, time=c.observed_at.astimezone(timezone.utc).isoformat(),
                                features=features, run=bundle.source_run_id))
    return sorted(history, key=lambda row:(row["time"],row["dataset"],row["capture"]), reverse=True)


def matches_discovery(capture, source):
    return (capture.status=="complete" and capture.language and capture.device!="unknown"
            and capture.requested_market==capture.effective_market==source.get("market")
            and capture.observed_at.date().isoformat()==source.get("observed")
            and all(getattr(capture,k).casefold()==source.get(k,"").casefold()
                    for k in ("engine","language","device")))


def keyword_ideas(query, rows):
    """Deduplicate direct suggestions while retaining contributing rows and surfaces."""
    from seo_analysis.research.discovery import key
    root = key(query)
    ideas = {}
    states = {}
    for row in rows:
        if row["parent"]!=query:
            continue
        surface = row["surface"]
        states[surface] = row["state"]
        if row["state"]!="observed":
            continue
        normalized = key(row["child"])
        if normalized and normalized!=root:
            idea = ideas.setdefault(normalized,dict(term=row["child"],sources=[]))
            idea["sources"].append(row)
    return states, list(ideas.values())
