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
