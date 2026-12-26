"""Owned search snapshot validation and compatible-grain calculations."""
import csv
from datetime import date
from hashlib import sha256
from io import StringIO
from math import isfinite
from urllib.parse import urlsplit

from seo_analysis.connectors.gsc import to_float


def metrics(rows):
    def total(key):
        values = [r.get(key) for r in rows]
        return sum(values) if values and None not in values else None

    clicks, impressions = total("clicks"), total("impressions")
    weighted = [r for r in rows if r.get("impressions")]
    position = None
    if impressions and all(r.get("rank") is not None for r in weighted):
        position = sum(r["rank"] * r["impressions"] for r in weighted) / impressions
    return dict(clicks=clicks, impressions=impressions, position=position,
                ctr=100 * clicks / impressions if impressions and clicks is not None else None)


def read_csv(raw):
    reader = csv.DictReader(StringIO(raw.decode("utf-8-sig"), newline=""), strict=True)
    aliases = {"top pages": "url", "page": "url", "position": "rank", "average position": "rank"}
    headers = [k.strip().lower() for k in reader.fieldnames or []]
    reader.fieldnames = [aliases.get(k, k) for k in headers]
    keys = set(reader.fieldnames)
    if (not {"clicks", "impressions"} <= keys or not keys.intersection({"date", "url"})
            or keys - {"date", "url", "clicks", "impressions", "ctr", "rank", "query"}
            or len(keys) != len(headers)):
        raise ValueError("Use Date and/or Page, Clicks, Impressions, optional CTR and Position.")
    rows, seen = [], set()
    for n, item in enumerate(reader, 2):
        if None in item or None in item.values() or n > 100001:
            raise ValueError(f"Check columns or 100,000 row limit at line {n}.")
        row = {"row": n}
        if "date" in keys:
            row["date"] = date.fromisoformat(item["date"].strip()).isoformat()
        if "url" in keys:
            row["url"] = item["url"].strip()
            parts = urlsplit(row["url"])
            if parts.scheme not in ("http", "https") or not parts.hostname or parts.username is not None:
                raise ValueError(f"Expected a complete page URL on line {n}.")
        if "query" in keys:
            query = item["query"].strip()
            if "date" not in row or "url" not in row or not query or len(query) > 512:
                raise ValueError(f"Query evidence needs Date, Page and a query of up to 512 characters on line {n}.")
            row["query"] = query
        identity = row.get("date"), row.get("url"), row.get("query")
        if identity in seen:
            raise ValueError(f"Duplicate measurement on line {n}. Use one row per date/page.")
        seen.add(identity)
        for k in ("clicks", "impressions", "rank"):
            value = item.get(k, "").strip()
            x = to_float(value) if value else None
            if value and (x is None or not isfinite(x) or x < 0 or (k != "rank" and x != int(x))):
                raise ValueError(f"Invalid {k} on line {n}.")
            row[k] = int(x) if x is not None and k != "rank" else x
        rows.append(row)
    if not rows:
        raise ValueError("No measurements in CSV.")
    return rows


def snapshot(property_id, start, end, files):
    start, end = date.fromisoformat(start).isoformat(), date.fromisoformat(end).isoformat()
    if not property_id or len(property_id) > 512 or not files or start > end:
        raise ValueError("Choose a property, a valid period and at least one GSC CSV.")
    data = {}
    hashes = {}
    for raw in files:
        rows = read_csv(raw)
        key = "pairs" if "query" in rows[0] else "pages" if "url" in rows[0] else "daily"
        if key in data or any(not start <= r.get("date", start) <= end for r in rows):
            raise ValueError("Use one CSV per grain and keep dates within the selected period.")
        data[key] = rows
        hashes[key] = sha256(raw).hexdigest()
    return dict(schema_version=1, source=dict(property=property_id, period_start=start, observed=end,
                hashes=hashes, search_type="web", provider="GSC CSV", timezone="America/Los_Angeles"), **data)
