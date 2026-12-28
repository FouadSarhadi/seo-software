"""Project-scoped keyword measurements for comparable snapshots."""
from collections import defaultdict
import json

from fastapi import HTTPException

from seo_analysis.core.tools import IMPORT
from seo_analysis.research.keyword_views import catalog_rows, matches
from seo_analysis.storage.keyword_store import keyword_key


def keyword_metrics(params, runs, detail, artifact, day, scope, state):
    catalogs = {}
    for run in runs:
        if run["tool"]!=IMPORT.id or run["status"]!="succeeded":
            continue
        meta = detail(run["id"])["manifest"]["parameters"]
        locale = (meta.get("locale") or "").replace("_","-").casefold()
        if (meta.get("kind")=="keywords" and meta.get("observed")==day
                and (not meta.get("device") or meta["device"].casefold() == scope[3])
                and locale==f"{scope[2]}-{scope[1]}".casefold()):
            catalogs[run["id"]] = meta.get("provider") or "Keyword import"
    chosen = params.get("metrics")
    grouped = defaultdict(list)
    intent = params.get("intent","").strip()
    minimum = params.get("min_demand","").strip()
    if chosen:
        if chosen not in catalogs:
            raise HTTPException(400,"Choose a project catalog matching date, market and language.")
        data = json.loads(artifact(detail(chosen),"dataset.json").read_text("utf8"))
        for row in catalog_rows(data,"","all","",""):
            grouped[keyword_key(row["term"])].append(row)
        state["metrics"]=chosen
        if intent:
            state["intent"]=intent
        if minimum:
            if not minimum.isdecimal() or len(minimum)>15:
                raise HTTPException(400,"Minimum reported volume must be a nonnegative integer.")
            state["min_demand"]=minimum
    elif minimum or intent:
        raise HTTPException(400,"Select a keyword catalog before filtering its measurements.")
    return catalogs, grouped


def strategy_rows(terms, grouped):
    rows = {}
    for term in terms:
        found = grouped.get(keyword_key(term), [])
        match = found[0] if len(found)==1 else {}
        volume = match.get("volume")
        if isinstance(volume,float) and volume.is_integer():
            volume = int(volume)
        rows[term] = dict(intent=match.get("intent") or "", volume=volume,
                          status="Ambiguous" if len(found)>1 else "Matched" if found else "Unmeasured",
                          question=matches(term,"","questions"), source=match.get("term",""))
    return rows
