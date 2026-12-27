"""Paired organic evidence. Never treat an unmeasured query as an absence."""
from collections import defaultdict
from calendar import monthrange
from datetime import date
from seo_analysis.core.urls import url_key


PERIODS = {"1M":1,"6M":6,"1Y":12,"2Y":24,"All time":0}


def history_days(days, end, period):
    """Inclusive calendar window ending at the selected snapshot, not wall time."""
    months = PERIODS[period]
    start = ""
    if months:
        anchor = date.fromisoformat(end)
        year,month = divmod(anchor.year*12+anchor.month-1-months,12)
        if year>0:
            start = date(year,month+1,min(anchor.day,monthrange(year,month+1)[1])).isoformat()
    return {day:days[day] for day in sorted(days) if start<=day<=end}


def pages_by_query(rows):
    pages = defaultdict(dict)
    for row in rows:
        for hit in row["hits"][0]:
            pages[url_key(hit.url)].setdefault(row["query"], hit.rank)
    return pages


def matched_pages(current, previous):
    common = current.keys() & previous.keys()
    now, then = pages_by_query(current.values()), pages_by_query(previous.values())
    result = []
    for url in sorted(now.keys() | then.keys()):
        new, old = now[url], then[url]
        a, b = old.keys() & common, new.keys() & common
        change = ("Unmeasured" if not (a or b) else "New" if not a else "Lost" if not b
                  else "Gained" if len(b)>len(a) else "Declined" if len(a)>len(b)
                  else "Changed" if a != b else "Stable")
        result.append(dict(url=url, total=len(new), best=min(new.values(), default=None),
                           before=len(a), after=len(b), gained=sorted(b-a), lost=sorted(a-b),
                           change=change, delta=len(b)-len(a) if a or b else None,
                           prior=sorted(old.keys())))
    return sorted(result, key=lambda r: -r["total"])


def rank_bands(depth):
    return [(lo,min(hi,depth)) for lo,hi in [(1,3),(4,10),(11,20),(21,50),(51,depth)] if lo<=depth]


def panel(rows, targets, bands):
    ranked = [s["ranks"] for s in rows]
    return [dict(target=t, keywords=sum(bool(r[i]) for r in ranked),
                 buckets=[sum(lo <= (r[i] or 0) <= hi for r in ranked) for lo,hi in bands])
            for i,t in enumerate(targets)]


def trend(days, current, targets, mode, bands):
    from seo_analysis.research.competitive import analyze
    for observed, values in sorted(days.items()):
        common = current.keys() & values.keys()
        subset = {q: values[q] for q in common}
        past = analyze({observed: subset}, observed, targets, mode)["samples"]
        yield observed, len(common), panel(past, targets, bands), panel(
            (current[q] for q in common), targets, bands)


def observed_channels(days, targets, mode, term, topic, channel, interval):
    """Count matching query-days once per target, even for multiple result URLs."""
    from urllib.parse import urlsplit
    from seo_analysis.research.competitive import matches
    from seo_analysis.storage.keyword_store import keyword_key

    periods = {}
    for day, captures in sorted(days.items()):
        period = day if interval=="days" else day[:7]
        rows = periods.setdefault(period,[dict(target=t,period=period,eligible=0,hits=0,slots=0,records=[],preview=[])
                                         for t in targets])
        for query,capture in sorted(captures.items()):
            if term.casefold() not in query.casefold() or (topic and (keyword_key(query).split() or [query])[0]!=topic):
                continue
            results = [r for r in capture.results if r.kind==channel]
            if channel=="paid" and not results:
                continue
            for row in rows:
                row["eligible"]+=1
                positions = []
                for result in results:
                    url = url_key(result.url)
                    if matches(urlsplit(url).hostname,url,row["target"],mode):
                        positions.append(result)
                row["hits"]+=bool(positions)
                row["slots"]+=len(positions)
                row["records"].append((day,query,capture.id,positions))
                if positions and len(row["preview"])<10:
                    row["preview"].append(row["records"][-1])
    return [r for rows in periods.values() for r in rows]
