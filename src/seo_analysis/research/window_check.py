"""Offline reconciliation of frozen forecasts and independently supplied outcome windows."""
from collections import Counter
import csv
from datetime import date
from io import StringIO

from seo_analysis.research import reliability

TOOL = "studio.window-check"
FILE = "windows.json"
VERSION = "matched-windows-v1"
KEY = "metric market segment entity item start end".split()
FORECAST = KEY + "model feature_version feature_source cutoff split issued prediction".split()
LABEL = KEY + "source minimum maximum".split()
OUTPUT = FORECAST + LABEL[len(KEY):] + ["status", "distance"]


def read_file(raw, fields):
    reader = csv.DictReader(StringIO(raw.decode("utf-8-sig"), newline=""), strict=True)
    if reader.fieldnames != fields:
        raise ValueError("Use the matching template headings in order.")
    result = {}
    for n, record in enumerate(reader, 2):
        if n>10001 or None in record or None in record.values():
            raise ValueError("Check column counts and the 10,000 row limit per file.")
        row = {k:v.strip() for k,v in record.items()}
        if any(len(v)>120 or (not v and k!="prediction") or any(ord(c)<32 for c in v)
               for k,v in row.items()):
            raise ValueError(f"Check required fields and identifier lengths on row {n}.")
        try:
            for field in ("start","end","issued","cutoff"):
                if field in row:
                    row[field] = date.fromisoformat(row[field]).isoformat()
            if row["metric"] not in reliability.METRICS or row["start"]>row["end"]:
                raise ValueError
            ceiling = 1 if row["metric"] in reliability.BINARY else 10**15
            if "prediction" in row:
                if row["split"] not in reliability.SPLITS or not row["cutoff"]<=row["issued"]<row["start"]:
                    raise ValueError
                value = float(row["prediction"]) if row["prediction"] else None
                if value is not None and (not 0<=value<=ceiling or row["split"]=="train"):
                    raise ValueError
                row["prediction"] = value
            else:
                lo,hi = int(row["minimum"]),int(row["maximum"])
                if not 0<=lo<=hi<=ceiling or (lo!=hi and row["metric"]!="search_volume"):
                    raise ValueError
                row.update(minimum=lo,maximum=hi)
        except (ValueError,OverflowError):
            raise ValueError(f"Invalid window, metric, split or value on row {n}.") from None
        key = tuple(row[k] for k in KEY)
        if key in result:
            raise ValueError("Duplicate window. Use a single source and one row per item and period.")
        result[key] = row
    if not result:
        raise ValueError("Both files need at least one record.")
    return result


def reconcile(forecast, labels):
    forecasts = read_file(forecast,FORECAST)
    observations = read_file(labels,LABEL)
    def single(rows, field):
        values = {row[field] for row in rows.values()}
        if len(values)!=1:
            raise ValueError(f"Use a single {field} per check.")
        return values.pop()
    metadata = {k:single(forecasts,k) for k in ("model","feature_version","feature_source","metric")}
    if single(observations,"metric")!=metadata["metric"]:
        raise ValueError("Use the same metric in both files.")
    metadata["source"] = single(observations,"source")
    if metadata["feature_source"].casefold()==metadata["source"].casefold():
        raise ValueError("Supply an independent outcome source.")
    reliability.partition([dict(r,source=metadata["source"]) for r in forecasts.values()])
    rows = []
    for key in sorted(forecasts.keys() | observations.keys()):
        f, observed = forecasts.get(key), observations.get(key)
        row = {**(f or {}),**(observed or {})}
        if not f:
            status = "Outcome only"
        elif not observed:
            status = "Forecast only"
        elif f["split"]=="train":
            status = "Training"
        elif f["prediction"] is None:
            status = "Abstained"
        elif f["metric"]!="search_volume":
            status = "Exact outcome"
        else:
            x,lo,hi = f["prediction"],row["minimum"],row["maximum"]
            status = "Below" if x<lo else "Above" if x>hi else "Inside"
            row["distance"] = max(lo-x,x-hi,0)
        rows.append(dict(row,status=status))
    counts = Counter(r["status"] for r in rows)
    lengths = {(date.fromisoformat(r["end"])-date.fromisoformat(r["start"])).days for r in forecasts.values()}
    leads = {(date.fromisoformat(r["start"])-date.fromisoformat(r["issued"])).days for r in forecasts.values()}
    if len(lengths)>1 or len(leads)>1:
        raise ValueError("Use one window duration and forecast horizon per check.")
    report = dict(version=VERSION,rows=rows,counts=dict(counts),**metadata)
    report["exact_count"] = sum(1 for _ in exact_rows(report))
    return report


def exact_rows(report):
    for row in report["rows"]:
        if "split" in row and "minimum" in row and row["minimum"]==row["maximum"]:
            yield [row["minimum"] if k=="actual" else row.get(k) for k in reliability.FIELDS]
