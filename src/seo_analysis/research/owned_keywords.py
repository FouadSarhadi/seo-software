"""Keyword Magic catalog built from exact query totals, never from page-query pairs."""
from collections import Counter, defaultdict
from datetime import date, timedelta

from seo_analysis.research.performance import metrics
from seo_analysis.research.keyword_signals import site_gaps
from seo_analysis.storage.keyword_store import keyword_key

TOOL = "studio.owned-keywords"
COLUMNS = {"site_clicks": "GSC clicks", "site_impressions": "GSC impressions",
           "site_ctr": "GSC CTR (%)", "site_position": "GSC position", "site_days": "Days seen",
           "site_change": "Click change", "site_gap": "CTR gap (clicks)", "origin": "Evidence"}


def _window(snapshot, span):
    meta = snapshot["source"]
    first = date.fromisoformat(meta["period_start"])
    end = date.fromisoformat(meta["observed"])
    if end<first:
        raise ValueError("Invalid snapshot dates.")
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
    return start, end, prior, required


def page_choices(snapshot, terms):
    """Exact query/page observations across the property. Never add these to query totals."""
    from seo_analysis.core.network import HttpOrigin

    start, end, _, days = _window(snapshot, 0)
    totals = defaultdict(Counter)
    seen = set()
    wanted = set(terms)
    for row in snapshot.get("pairs", []):
        q, url, day = row.get("query"), row.get("url"), row.get("date")
        if day not in days or q not in wanted:
            continue
        if not isinstance(url, str) or (q,url,day) in seen:
            raise ValueError("Invalid or repeated daily query and page.")
        HttpOrigin.from_url(url)
        seen.add((q,url,day))
        for key in ("impressions", "clicks"):
            value = row.get(key)
            if type(value) not in (int,float) or value<0 or not float(value).is_integer():
                raise ValueError("Invalid page metrics.")
            totals[q,url][key] += int(value)
    pages = {q:[] for q in terms}
    for (q,url), counts in totals.items():
        pages[q].append(dict(url=url, **counts))
    for options in pages.values():
        options.sort(key=lambda r:(-r["impressions"],r["url"]))
    return dict(start=start.isoformat(),end=end.isoformat(),pages=pages)


def build_catalog(snapshot, source_id, span, supplement=None, supplement_id=""):
    meta = snapshot["source"]
    start, end, prior, required = _window(snapshot, span)
    first = date.fromisoformat(meta["period_start"])
    span = len(required)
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


def add_gaps(data):
    # Calculate peers across the original property snapshot, before filters or joins.
    peers = site_gaps(data["rows"])
    for row in data["rows"]:
        row["benchmark"] = peers.get(row["row"])
        row["site_gap"] = (row["benchmark"] or {}).get("gap")


def attach(data,site,catalog_id):
    """Keep the original catalog row IDs, market, order, measurements and provenance."""
    add_gaps(site)
    by_term = {r["query"]:r for r in site["rows"] if r.get("site_days")}
    source = site["source"]
    base = data["source"]
    external = {k:base.get(k) for k in ("provider","locale","device","observed")}
    joined = dict(base, gsc=source["gsc"],property=source["property"],prior=source.get("prior",""),
                  site_end=source["observed"],site_start=source["period_start"],supplement=catalog_id,
                  overlay=True,external=external)
    rows = []
    for original in data["rows"]:
        other = by_term.get(original["query"])
        row = dict(original)
        for key in (*COLUMNS,"benchmark","variants"):
            row[key] = other.get(key) if other else None
        row.update(origin="Both" if other else "Catalog",catalog_rows=[original["row"]])
        rows.append(row)
    return dict(data,source=joined,rows=rows)
