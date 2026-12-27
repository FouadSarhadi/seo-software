"""Offline forward validation of supplied predictions against independent labels."""
from collections import defaultdict
import csv
from datetime import date
from io import StringIO
from statistics import mean, median

VERSION = "forward-check-v1"
TOOL = "studio.reliability"
FILE = "validation.json"
BINARY = {"top10", "link_retained", "ai_mention", "ai_citation"}
METRICS = BINARY | {"search_volume", "gsc_clicks", "ga4_sessions", "referring_domains"}
FIELDS = "model,metric,market,segment,source,entity,item,split,issued,start,end,actual,prediction,low,high".split(",")
SPLITS = ("train", "validation", "test")


def parse(raw):
    reader = csv.DictReader(StringIO(raw.decode("utf-8-sig"), newline=""))
    if reader.fieldnames != FIELDS:
        raise ValueError("Use the columns in the downloadable template, in order.")
    rows = []
    for n,raw_row in enumerate(reader,2):
        if None in raw_row or None in raw_row.values() or n>10001:
            raise ValueError("Check column counts and the 10,000 row limit.")
        row = {k:v.strip() for k,v in raw_row.items()}
        if any(not row[k] or len(row[k])>120 for k in FIELDS[:11]):
            raise ValueError(f"Row {n} needs identifiers, a split and dates.")
        if row["metric"] not in METRICS or row["split"] not in SPLITS:
            raise ValueError(f"Row {n} has an unknown metric or split.")
        try:
            for k in ("issued","start","end"):
                row[k] = date.fromisoformat(row[k]).isoformat()
            if not row["issued"] < row["start"] <= row["end"]:
                raise ValueError
            binary = row["metric"] in BINARY
            for k in ("actual","prediction","low","high"):
                v = float(row[k]) if row[k] else None
                if v is not None and not 0<=v<=(1 if binary else 10**15):
                    raise ValueError
                row[k] = v
            if row["actual"] is None or not row["actual"].is_integer():
                raise ValueError
            lo,hi,y = row["low"],row["high"],row["prediction"]
            if (lo is None)!=(hi is None) or (lo is not None and (y is None or not lo<=y<=hi)):
                raise ValueError
            if row["split"]=="train" and y is not None:
                raise ValueError
        except (ValueError,OverflowError):
            raise ValueError(f"Row {n} has invalid dates, outcome, prediction or bounds.") from None
        rows.append(row)
    if not rows or len({r["model"] for r in rows})!=1:
        raise ValueError("Supply one named model version per file.")
    return sorted(rows,key=lambda r:tuple(r[k] for k in FIELDS[:11]))


def summarize(key, rows):
    metric,market,segment,source = key
    binary = metric in BINARY
    parts = {s:[r for r in rows if r["split"]==s] for s in SPLITS}
    train = [r["actual"] for r in parts["train"]]
    baseline = (mean(train) if binary else median(train)) if train else None
    summary = dict(metric=metric,market=market,segment=segment,source=source,train=len(train),
                   baseline=baseline,loss="Brier" if binary else "MAE",periods=[],reasons=[])
    reasons = summary["reasons"]
    if not train:
        reasons.append("No training baseline")
    if len(train)<30 or len({r["entity"] for r in parts["train"]})<3:
        reasons.append("training has fewer than 30 observations or 3 entities")
    durations = {(date.fromisoformat(r["end"])-date.fromisoformat(r["start"])).days for r in rows}
    horizons = {(date.fromisoformat(r["start"])-date.fromisoformat(r["issued"])).days for r in rows}
    if len(durations)>1 or len(horizons)>1:
        reasons.append("Observation lengths or forecast lead times differ")
    if binary and len(set(train))<2:
        reasons.append("Training needs both outcomes")
    for split in SPLITS[1:]:
        cohort = parts[split]
        scored = [r for r in cohort if r["prediction"] is not None]
        bounded = [r for r in scored if r["low"] is not None]
        entities = len({r["entity"] for r in scored})
        def loss(value,actual):
            return (value-actual)**2 if binary else abs(value-actual)
        error = mean(loss(r["prediction"],r["actual"]) for r in scored) if scored else None
        naive = mean(loss(baseline,r["actual"]) for r in scored) if scored and train else None
        bias = mean(r["prediction"]-r["actual"] for r in scored) if scored else None
        covered = sum(r["low"]<=r["actual"]<=r["high"] for r in bounded)
        bands = []
        if binary:
            for i in range(5):
                sample = [r for r in scored if min(int(r["prediction"]*5),4)==i]
                if sample:
                    bands.append(dict(start=i*20,end=(i+1)*20,n=len(sample),
                        predicted=mean(r["prediction"] for r in sample),observed=mean(r["actual"] for r in sample)))
        misses = sorted(scored,key=lambda r:-abs(r["prediction"]-r["actual"]))[:5]
        examples = [dict(entity=r["entity"],item=r["item"],start=r["start"],end=r["end"],
                         predicted=r["prediction"],actual=r["actual"],residual=r["prediction"]-r["actual"])
                    for r in misses if r["prediction"]!=r["actual"]]
        summary["periods"].append(dict(split=split,total=len(cohort),scored=len(scored),entities=entities,
            bands=bands,examples=examples,
            error=error,naive=naive,bias=bias,bounded=len(bounded),covered=covered))
        if len(scored)<30 or entities<3:
            reasons.append(split+" has fewer than 30 predictions or 3 entities")
        if binary and len({r["actual"] for r in scored})<2:
            reasons.append(split+" needs both outcomes")
        if len(scored)<len(cohort):
            reasons.append(split+" includes abstentions")
        if naive is not None and error>=naive:
            reasons.append(split+" does not beat baseline")
    return summary


def partition(rows):
    """Validate holdout isolation before joining or scoring any observations."""
    grouped,windows = defaultdict(list),defaultdict(list)
    entity_splits = {}
    for r in rows:
        key = tuple(r[k] for k in ("metric","market","segment","source"))
        grouped[key].append(r)
        entity = r["entity"].casefold()
        if entity_splits.setdefault(entity,r["split"])!=r["split"]:
            raise ValueError("Keep each entity in a single split.")
        windows[r["metric"],r["market"],entity,r["item"].casefold()].append((r["start"],r["end"]))
    for intervals in windows.values():
        intervals.sort()
        if any(b[0]<=a[1] for a,b in zip(intervals,intervals[1:])):
            raise ValueError("Duplicate or overlapping observations for the same metric and item.")
    last = ""
    for split in SPLITS:
        sample = [r for r in rows if r["split"]==split]
        if sample:
            if min(r["issued"] for r in sample)<=last:
                raise ValueError("Issue each split after all outcomes in the preceding splits.")
            last = max(r["end"] for r in sample)
    if len(grouped)>200:
        raise ValueError("Limit the file to 200 segments.")
    return grouped


def evaluate(raw):
    rows = parse(raw)
    grouped = partition(rows)
    return dict(version=VERSION,model=rows[0]["model"],rows=rows,
                groups=[summarize(k,v) for k,v in sorted(grouped.items())])
