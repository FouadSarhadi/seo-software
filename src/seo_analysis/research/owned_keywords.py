"""Keyword Magic catalog built from exact query totals, never from page-query pairs."""
from collections import Counter, defaultdict
from datetime import date, timedelta

from seo_analysis.research.performance import metrics
from seo_analysis.storage.keyword_store import keyword_key

TOOL = "studio.owned-keywords"
COLUMNS = {"site_clicks": "GSC clicks", "site_impressions": "GSC impressions",
           "site_ctr": "GSC CTR (%)", "site_position": "GSC position", "site_days": "Days seen",
           "site_change": "Click change", "origin": "Evidence"}


def build_catalog(snapshot, source_id, span, supplement=None, supplement_id=""):
    meta = snapshot["source"]
    first = date.fromisoformat(meta["period_start"])
    end = date.fromisoformat(meta["observed"])
    if span==0:
        span = min(28,(end-first).days+1)
    elif span not in (7, 28, 56) or (end-first).days+1 < span:
        raise ValueError("Choose a shorter window or sync more days in Dashboard.")
    if meta.get("partial") or meta.get("capped") or meta.get("search_type") != "web":
        raise ValueError("Choose a complete Web search snapshot.")
    start = end-timedelta(days=span-1)
    prior = start-timedelta(days=span)
    days = [r["date"] for r in snapshot.get("daily", [])]
    required = {(end-timedelta(days=i)).isoformat() for i in range(span)}
    if not required.issubset(days) or len(set(days))!=len(days):
        raise ValueError("Incomplete daily coverage. Retry the sync in Dashboard.")
    current, previous = defaultdict(list), defaultdict(list)
    seen = set()
    for row in snapshot.get("queries", []):
        term = row.get("query")
        if not term or not keyword_key(term) or len(term)>512:
            continue
        day = date.fromisoformat(row["date"])
        if row.get("url") or (day,term) in seen or not first <= day <= end:
            raise ValueError("Expected distinct daily property queries. Retry the sync.")
        seen.add((day,term))
        if day>=start:
            current[term].append(row)
        elif day>=prior:
            previous[term].append(row)
    if not current:
        raise ValueError("No property queries in this period. Use Dashboard to sync Web search data.")
    extra = supplement or {}
    imported = defaultdict(list)
    for row in extra.get("rows", []):
        if row.get("query") and len(row["query"])<=512:
            imported[row["query"]].append(row)
    terms = sorted(current.keys() | imported.keys())
    if len(terms)>50000:
        raise ValueError("Over 50,000 keywords. Choose a shorter period or a smaller catalog.")
    variants = Counter(keyword_key(t) for t in terms)
    records = []
    for n, term in enumerate(terms,1):
        observations = current.get(term, [])
        values = metrics(observations)
        earlier = previous.get(term, [])
        change = None
        if prior>=first and len(earlier)==len(observations)==span and values["clicks"] is not None:
            before = metrics(earlier)["clicks"]
            if before is not None:
                change = values["clicks"]-before
        matches = imported.get(term, [])
        external = matches[0] if len(matches)==1 else {}
        origin = "Both" if observations and matches else "GSC" if observations else "Catalog"
        if len(matches)>1:
            origin += " · ambiguous"
        records.append(dict(row=n, query=term, origin=origin, variants=variants[keyword_key(term)],
                            catalog_rows=[r["row"] for r in matches], site_days=len(observations) or None,
                            site_change=change, **{"site_"+k:round(v,2) if v is not None else None
                                                   for k,v in values.items()},
                            **{k:external.get(k) for k in ("volume","intent","difficulty","cpc_usd")}))
    ext = extra.get("source",{})
    source = dict(kind="keywords", provider="Search Console · "+meta["property"], property=meta["property"],
                  observed=end.isoformat(), period_start=start.isoformat(), gsc=source_id,
                  prior=prior.isoformat() if prior>=first else "", locale="", device="",
                  supplement=supplement_id, external={k:ext.get(k) for k in ("provider","locale","device","observed")},
                  mapping={k:k for k in ("intent","difficulty","cpc_usd") if k in ext.get("mapping",{})})
    return dict(schema_version=1,source=source,rows=records)
