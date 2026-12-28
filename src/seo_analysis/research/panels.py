"""Versioned, offline panel measures. No modeled traffic or AI inference."""
from collections import Counter, defaultdict
from datetime import date, datetime, timezone
from statistics import median
from fractions import Fraction
from hashlib import sha256
import json
import re
from urllib.parse import urlsplit

from pydantic import AwareDatetime, BaseModel, ConfigDict, Field, field_validator

from seo_analysis.core.urls import url_key
from seo_analysis.research.competitive import index
from seo_analysis.research.links import domain, endpoint

FORMULA = "organic-panel-v1"
AI_TOOL = "studio.answers"
AI_FILE = "answers.json"


class Answer(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    id: str = Field(min_length=1,max_length=100)
    platform: str = Field(min_length=1,max_length=100)
    model: str = Field(min_length=1,max_length=100)
    language: str = Field(min_length=1,max_length=30)
    observed_at: AwareDatetime
    prompt: str = Field(min_length=1,max_length=2000)
    answer: str = Field(min_length=1,max_length=50000)
    citations: list[str] = Field(max_length=100)

    @field_validator("citations")
    @classmethod
    def validate_urls(cls,values):
        for value in values:
            endpoint(value)
        return values


def parse_answers(raw):
    rows = json.loads(raw)
    if not isinstance(rows,list) or not 1<=len(rows)<=1000:
        raise ValueError("Supply a JSON array with 1-1,000 answer records.")
    answers = [Answer.model_validate(r).model_dump(mode="json") for r in rows]
    if len({r["id"] for r in answers})!=len(answers):
        raise ValueError("Repeated answer ID.")
    return answers


def answers_model(rows, filters):
    names = list(dict.fromkeys(t.strip() for t in filters.get("brands","").splitlines() if t.strip()))
    if len(names)>5 or any(len(n)>120 for n in names):
        raise ValueError("Enter up to five brand names, each up to 120 characters.")
    aliases = {}
    labels = set()
    for line in names:
        variants = [v.strip() for v in line.split("|")]
        if len(variants)>6 or not all(variants):
            raise ValueError("Use one name and up to five non-empty aliases per line.")
        for v in variants:
            if v.casefold() in labels:
                raise ValueError("Each brand or alias must occur only once.")
            labels.add(v.casefold())
        aliases[variants[0]]=variants
    names = list(aliases)
    patterns = {n:re.compile(r"(?<!\w)(?:"+ "|".join(map(re.escape,variants))+r")(?!\w)",re.I)
                for n,variants in aliases.items()}
    options = {k:sorted({r[k] for r in rows}) for k in ("platform","language","model")}
    answers, citations = [], defaultdict(set)
    counts = dict.fromkeys(names,0)
    for r in rows:
        day = datetime.fromisoformat(r["observed_at"]).astimezone(timezone.utc).date().isoformat()
        if (any(filters.get(k) and filters[k]!=r[k] for k in options)
                or filters.get("q","").casefold() not in r["prompt"].casefold()
                or filters.get("start","")>day or day>(filters.get("end") or "9999-12-31")):
            continue
        mentions = [name for name,pattern in patterns.items() if pattern.search(r["answer"])]
        for n in mentions:
            counts[n]+=1
        sites = {endpoint(url)[1] for url in r["citations"]}
        for site in sites:
            citations[site].add(r["id"])
        answers.append(dict(r,mentions=mentions,sites=sites,day=day))
    repeats = defaultdict(list)
    urls = defaultdict(set)
    for r in answers:
        repeats[r["platform"],r["model"],r["language"],r["prompt"]].append(r)
        for url in r["citations"]:
            urls[url_key(url)].add(r["id"])
    series = []
    comparisons = []
    associated = {n:Counter() for n in names}
    no_source = Counter()
    for answer in answers:
        for name in answer["mentions"]:
            associated[name].update(answer["sites"])
            if not answer["sites"]:
                no_source[name] += 1
    for key,records in sorted(repeats.items()):
        records.sort(key=lambda r:(datetime.fromisoformat(r["observed_at"]),r["id"]))
        first,last = records[0]["day"],records[-1]["day"]
        if first!=last:
            snapshots = []
            for day in (first,last):
                subset = [r for r in records if r["day"]==day]
                domains = Counter(site for r in subset for site in r["sites"])
                snapshots.append(dict(day=day,records=subset,n=len(subset),domains=domains,
                    cited=sum(bool(r["sites"]) for r in subset),
                    mentions=Counter(n for r in subset for n in r["mentions"])))
            comparisons.append(dict(key=key,snapshots=snapshots))
        series.append(dict(key=key,n=len(records),first=records[0]["observed_at"],last=records[-1]["observed_at"],
                           mentions={n:sum(n in r["mentions"] for r in records) for n in names},
                           cited=sum(bool(r["sites"]) for r in records)))
    shown = [r for r in answers if (not filters.get("site") or filters["site"] in r["sites"])
             and (not filters.get("prompt") or filters["prompt"]==r["prompt"])
             and (not filters.get("uncited") or not r["sites"])]
    return dict(comparisons=comparisons,associated=associated,no_source=no_source,
                options=options,counts=counts,answers=shown,total=len(answers),series=series,
                urls=sorted(urls.items(),key=lambda i:(-len(i[1]),i[0])),aliases=aliases,
                uncited=sum(not r["sites"] for r in answers),
                citations=sorted(citations.items(),key=lambda i:(-len(i[1]),i[0])))


def scopes_for(bundle):
    groups, excluded = index(bundle)
    scopes = {sha256(json.dumps(key).encode()).hexdigest()[:16]:key for key in groups}
    return groups, scopes, excluded


def slots(capture):
    return {r.rank:url_key(r.url) for r in capture.results if r.kind=="organic"}


def panel_model(days, params):
    all_dates = sorted(days)
    start,end = params.get("start") or all_dates[0], params.get("end") or all_dates[-1]
    if start not in days or end not in days or start>end:
        raise ValueError("Choose an ordered interval of available dates.")
    days = {day:values for day,values in days.items() if start<=day<=end}
    dates = sorted(days)
    requested = {v.strip() for v in params.get("terms","").splitlines() if v.strip()}
    if len(requested)>100 or len(params.get("terms",""))>4000 or len(params.get("category",""))>80:
        raise ValueError("Use up to 100 exact queries, 4,000 characters and an 80-character category.")
    if params.get("category","").strip() and not requested:
        raise ValueError("Add exact queries for this custom category.")
    limit = float(params["threshold"]) if params.get("threshold") else None
    if limit is not None and not 0<=limit<=100:
        raise ValueError("Choose a turnover threshold from 0 to 100.")
    query = params.get("q","").casefold()
    pool = requested or set.union(*(set(d) for d in days.values()))
    eligible = {q for q in pool if query in q.casefold()}
    absent = {q:[date for date in dates if q not in days[date] or not slots(days[date][q])]
              for q in sorted(eligible)}
    omitted = {q:missing for q,missing in absent.items() if missing}
    panel = sorted(eligible-omitted.keys())
    chosen = params.get("day") or dates[-1]
    if chosen not in days:
        raise ValueError("Date outside this panel.")
    fingerprint = sha256(json.dumps([FORMULA,dates,panel]).encode()).hexdigest()[:12]
    timeline, changes, scores = [], [], {}
    prior = None
    stable = []
    for day in dates:
        ranks, observed = {}, {}
        diff = []
        for term in panel:
            capture = days[day][term]
            positions = observed[term] = slots(capture)
            for rank,url in sorted(positions.items()):
                site = domain(urlsplit(url).hostname)
                ranks.setdefault(site,{}).setdefault(term,(rank,url,capture.id))
            if prior is not None:
                before = prior[term]
                union = sorted(before.keys() | positions.keys())
                changed = [(slot,before.get(slot),positions.get(slot)) for slot in union
                           if before.get(slot)!=positions.get(slot)]
                if union:
                    shared = before.keys() & positions.keys()
                    replacements = sum(before[k]!=positions[k] for k in shared)
                    diff.append(dict(term=term,changed=changed,slots=len(union),shared=len(shared),
                                     matched=100*replacements/len(shared) if shared else None,
                                     score=100*len(changed)/len(union),capture=capture.id))
        scores[day] = {host:(sum((Fraction(1,v[0]) for v in rows.values()),Fraction()),rows)
                       for host,rows in ranks.items()}
        timeline.append(dict(day=day,available=len(days[day]),measured=len(diff),
                             value=sum(item["score"] for item in diff)/len(diff) if diff else None))
        point = timeline[-1]
        point.update(retained=len(panel),available=sum(q in days[day] and bool(slots(days[day][q])) for q in eligible),
                     alert=limit is not None and point["value"] is not None and point["value"]>=limit)
        gap = (date.fromisoformat(day)-date.fromisoformat(timeline[-2]["day"])).days if prior is not None else None
        same_slots = bool(diff) and all(c["shared"]==c["slots"] for c in diff)
        matched = [c["matched"] for c in diff if c["matched"] is not None]
        if gap!=1 or not same_slots:
            stable.clear()
        baseline = median(stable[-7:]) if len(stable)>=7 else None
        point.update(gap=gap,shared=sum(c["shared"] for c in diff),union=sum(c["slots"] for c in diff),
                     matched=sum(matched)/len(matched) if matched else None,matched_queries=len(matched),
                     baseline=baseline,delta=point["value"]-baseline if baseline is not None else None,
                     stable_days=min(len(stable),7))
        if gap==1 and same_slots:
            stable.append(point["value"])
        if chosen==day:
            reading = point
            changes = sorted(diff,key=lambda d:(-d["score"],d["term"]))
        prior = observed

    def places(day):
        result = {}
        last = None
        for position,(host,(score,_)) in enumerate(sorted(scores[day].items(),key=lambda i:(-i[1][0],i[0])),1):
            if last!=score:
                tied = position
            result[host] = tied
            last = score
        return result

    current = places(chosen)
    pos = dates.index(chosen)
    previous = dates[pos-1] if pos else None
    old = places(previous) if previous else {}
    ranking = []
    for host,place in current.items():
        score, hits = scores[chosen][host]
        earlier = scores[previous].get(host) if previous else None
        ranking.append(dict(host=host,place=place,score=float(score),hits=hits,old_place=old.get(host),
                            old_score=float(earlier[0]) if earlier else None,old_hits=earlier[1] if earlier else {},
                            move=old[host]-place if host in old else None))
    order = params.get("order")
    if order in ("gains","losses"):
        ranking.sort(key=lambda r:(r["move"] is None,(r["move"] or 0)*(-1 if order=="gains" else 1)))
    for change in changes:
        change["entered"] = sum(old is None for _,old,new in change["changed"])
        change["missing"] = sum(new is None for _,old,new in change["changed"])
        change["replaced"] = len(change["changed"])-change["entered"]-change["missing"]
        change["prior_capture"] = days[previous][change["term"]].id
    return dict(reading=reading,dates=dates,day=chosen,previous=previous,timeline=timeline,ranking=ranking,
                all_dates=all_dates,omitted=omitted,eligible=len(eligible),limit=limit,
                alert_days=[p["day"] for p in timeline if p["alert"]],
                panel=panel,changes=changes,fingerprint=fingerprint,departed=sorted(old.keys()-current.keys()))
