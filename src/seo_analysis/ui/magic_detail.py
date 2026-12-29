"""Read-only exact keyword lookups, scoped to the current project's successful runs."""
from collections import Counter, defaultdict

from fastapi import HTTPException
from seo_analysis.research.keyword_views import catalog_rows, matches
from seo_analysis.storage.keyword_store import keyword_key
from seo_analysis.ui.keyword_routes import catalog_market, volume_history


def average_kd(rows):
    counts = Counter(keyword_key(r["term"]) for r in rows)
    values = [r["difficulty"] for r in rows if counts[keyword_key(r["term"])]==1
              and r["difficulty"] is not None]
    return round(sum(values)/len(values),1) if values else None


def observations(project, terms, catalog, datasets, load):
    country = catalog.get("catalog_country")
    language = catalog.get("catalog_language")
    device = catalog["catalog_source"].get("device")
    latest = {}
    for run in datasets:
        for cap in load(project,run["id"]).captures:
            if (cap.query not in terms or cap.status not in {"complete","partial"}
                    or cap.engine.casefold()!="google"
                    or (language and language!=(cap.language or "").lower())
                    or (device and device.lower()!=cap.device)
                    or (country and (country!=cap.requested_market or cap.effective_market not in (None,country)))):
                continue
            if cap.query not in latest or cap.observed_at > latest[cap.query].observed_at:
                latest[cap.query] = cap
    return latest


def overview(catalog, row_id, runs, load_data, serp):
    row = next((r for r in catalog["keyword_rows"] if str(r["row"])==row_id),None)
    if not row:
        raise HTTPException(404,"Choose a visible keyword.")
    term = row["term"]
    source = catalog["catalog_source"]
    data = load_data(catalog["catalog"])
    tokens = set(keyword_key(term).split())
    alternatives = []
    for item in catalog_rows(data,"","all","",""):
        words = set(keyword_key(item["term"]).split())
        if item["term"]!=term and words & tokens:
            alternatives.append((len(words & tokens)/len(words | tokens),item))
    alternatives.sort(key=lambda x:(-x[0],-(x[1]["volume"] or 0),x[1]["term"]))
    def related(is_question):
        return [dict(term=r["term"],volume=r["volume"]) for _,r in alternatives
                if (matches(r["term"],"","questions") or r["term"].lower().startswith(("is ","are ","can ","does ","do ","آیا ")))==is_question][:3]

    complete = {r["id"] for r in runs if r["status"]=="succeeded"}
    countries = defaultdict(list)
    series = []
    if not source.get("gsc"):
        for c in catalog["catalogs"]:
            if c["owned"] or c["id"] not in complete or c["label"]!=source.get("provider"):
                continue
            other = load_data(c["id"]) if c["id"]!=catalog["catalog"] else data
            meta = other["source"]
            if meta.get("provider")!=source.get("provider") or meta.get("device")!=source.get("device"):
                continue
            series.append((c["id"],other))
            country = catalog_market(meta)
            if country and source.get("observed") and meta.get("observed")==source["observed"]:
                countries[country].extend(r.get("volume") for r in other["rows"] if r.get("query")==term)
    trend = volume_history(source,series,[term]).get(term,[]) if series else []
    cap = serp.get(term)
    return dict(row=row,questions=related(True),related=related(False),
                countries={k:v[0] for k,v in countries.items() if len(v)==1 and v[0] is not None},
                trend=[dict(date=p["day"],volume=p["volume"]) for p in trend[-12:]],
                capture=cap.model_dump(mode="json") if cap else None)
