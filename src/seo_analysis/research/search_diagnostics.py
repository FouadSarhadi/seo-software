"""Descriptive signals for an exact Search Console grain and date range."""
from collections import defaultdict
from datetime import date

from seo_analysis.research.owned import measured
from seo_analysis.research.performance import metrics


SIGNALS = {"": "All rows", "loss": "Lost clicks", "decay": "Repeated declines",
           "ctr": "Lower CTR", "overlap": "Shared queries"}
EXPORT_FIELDS = ["prior_clicks", "older_clicks", "prior_impressions", "prior_ctr", "ctr_delta_pp",
                 "impression_effect", "ctr_effect", "prior_rate_gap", "overlap_urls"]


def annotate(view, data, page, query_mode):
    """Use a separate current-window overlap index. Never sum URLs into query totals."""
    start, end = view["start"], view["end"]
    width = (date.fromisoformat(end)-date.fromisoformat(start)).days+1
    prior_start = view["previous"]
    meta = view["meta"]
    partial = meta.get("partial") or meta.get("capped")
    old_start = ""
    if prior_start and date.fromisoformat(prior_start).toordinal()>width:
        old_start = date.fromordinal(date.fromisoformat(prior_start).toordinal()-width).isoformat()
        if old_start < meta.get("period_start",""):
            old_start = ""
    profile = "pairs" if page else ("queries" if query_mode else "pages")
    key = "query" if query_mode else "url"
    prior, older = defaultdict(list), defaultdict(list)
    if prior_start and not partial:
        for record in data.get(profile,data.get("rows",[])):
            day = record.get("date") or ""
            if not day or day>=start or (page and record.get("url")!=page):
                continue
            if day>=prior_start:
                prior[record.get(key)].append(record)
            elif old_start and day>=old_start:
                older[record.get(key)].append(record)

    by_query = defaultdict(lambda: defaultdict(set))
    if page:
        wanted = {r["name"] for r in view["rows"]}
        for record in data.get("pairs",[]):
            day = record.get("date") or ""
            if (start<=day<=end and record.get("query") in wanted and record.get("url")
                    and (record.get("impressions") or 0)>0):
                by_query[record["query"]][record["url"]].add(day)
    for row in view["rows"]:
        row.update(dict.fromkeys(EXPORT_FIELDS))
        name = row["name"]
        signals = []
        if row["change"] is not None and not partial and prior_start:
            before = metrics(prior[name])
            row.update(prior_clicks=before["clicks"],prior_impressions=before["impressions"],prior_ctr=before["ctr"])
            if row["change"]<0:
                signals.append("loss")
            if measured(older[name],width):
                row["older_clicks"] = metrics(older[name])["clicks"]
                if row["older_clicks"]>before["clicks"]>row["clicks"]:
                    signals.append("decay")
            if before["ctr"] is not None and row["ctr"] is not None:
                # Symmetric decomposition splits the interaction equally between both effects.
                pp = row["ctr"]-before["ctr"]
                row.update(ctr_delta_pp=pp,
                    impression_effect=(row["impressions"]-before["impressions"])*(before["ctr"]+row["ctr"])/200,
                    ctr_effect=pp*(before["impressions"]+row["impressions"])/200,
                    prior_rate_gap=-pp*row["impressions"]/100)
                if pp<0:
                    signals.append("ctr")
        if page:
            days = by_query[name].get(page,set())
            row["overlaps"] = sorted(((url,len(days & seen)) for url,seen in by_query[name].items()
                                      if url!=page and not days.isdisjoint(seen)),key=lambda pair:(-pair[1],pair[0]))
            if days:
                row["overlap_urls"] = len(row["overlaps"])
            if row["overlaps"]:
                signals.append("overlap")
        row["signals"] = signals
    view.update(older_start=old_start,diagnostic_days=width)
