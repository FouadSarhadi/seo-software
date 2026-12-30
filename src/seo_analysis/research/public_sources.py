"""User-triggered public observations. No arbitrary URL fetches or credential inputs."""
from datetime import datetime, timezone
import re
import csv
from io import StringIO
from math import sqrt
from datetime import date

import requests

from seo_analysis.research.keyword_suggestions import _get

TOOL = "studio.public-sources"
FILE = "public-sources.json"
NAMES = {"status": "Google Search Status", "archive": "Wayback Machine", "dns": "Google Public DNS"}


def domain(value):
    host = value.strip().rstrip(".").encode("idna").decode("ascii").lower()
    labels = host.split(".")
    if (len(host) > 253 or len(labels) < 2 or labels[-1] in {"internal", "localhost", "local"}
            or labels[-1].isdigit() or any(
                not re.fullmatch(r"[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?", label) for label in labels)):
        raise ValueError("Enter a public domain without a URL path.")
    return host


def observe(key, host):
    if key == "status":
        feed = _get("https://status.search.google.com/incidents.json", {})
        if not isinstance(feed, list):
            raise ValueError
        rows = []
        for incident in sorted(feed, key=lambda i: i["begin"], reverse=True)[:12]:
            start = datetime.fromisoformat(incident["begin"]).date()
            end = datetime.fromisoformat(incident["end"]).date() if incident.get("end") else None
            if end and end < start:
                raise ValueError
            rows.append([str(start), str(end or "No end reported"), str(incident["external_desc"])[:300]])
        return rows
    if key == "archive":
        data = _get("https://archive.org/wayback/available", {"url": host})
        if data["url"].lower().rstrip("/") != host:
            raise ValueError
        snap = data["archived_snapshots"].get("closest")
        if not snap or not snap.get("available"):
            return []
        date = datetime.strptime(snap["timestamp"], "%Y%m%d%H%M%S")
        return [[date.isoformat() + "Z", "Closest capture", "HTTP " + str(snap["status"])]]
    rows = []
    for kind, number in (("A", 1), ("AAAA", 28)):
        reply = _get("https://dns.google/resolve", {"name": host, "type": kind})
        question = reply["Question"][0]
        if (reply["Status"] not in (0, 3) or reply.get("TC") or question["type"] != number
                or question["name"].rstrip(".").lower() != host):
            raise ValueError
        count = len({a["data"] for a in reply.get("Answer", []) if a["type"] == number})
        rows.append([kind, str(count), "Domain not found" if reply["Status"] == 3 else
                     "Addresses returned" if count else "No addresses returned"])
    return rows


def collect(raw, choices):
    keys = [k for k in NAMES if k in choices]
    if not keys or set(choices) != set(keys):
        raise ValueError("Choose available providers.")
    host = domain(raw) if set(keys) - {"status"} else ""
    results = []
    for key in keys:
        try:
            rows = observe(key, host)
            state = "Observed" if rows else "No records"
        except (ValueError, TypeError, KeyError, IndexError, AttributeError, OverflowError,
                RecursionError, requests.RequestException):
            rows, state = [], "Unavailable"
        results.append(dict(key=key, source=NAMES[key], state=state, rows=rows))
    return dict(version=1, observed=datetime.now(timezone.utc).isoformat(), domain=host, results=results)


ENGINES = ("Bing Webmaster Tools", "Yandex Webmaster")


def query_report(raw, engine, site, start, end, scope):
    """One aggregate per query. Compare Wilson upper bounds to a descriptive baseline."""
    if (engine not in ENGINES or not 0 < len(scope.strip()) <= 100
            or not date.fromisoformat(start) <= date.fromisoformat(end) <= datetime.now(timezone.utc).date()):
        raise ValueError
    host = domain(site)
    text = raw.decode("utf-16" if raw.startswith((b"\xff\xfe", b"\xfe\xff")) else "utf-8-sig")
    reader = csv.reader(StringIO(text), dialect=csv.Sniffer().sniff(text[:8192], delimiters=",;\t"))
    aliases = {"keyword": "query", "keywords": "query", "search query": "query",
               "top queries": "query", "запрос": "query", "поисковый запрос": "query",
               "клики": "clicks", "показы": "impressions", "کلیک": "clicks",
               "نمایش": "impressions", "عبارت": "query"}
    headers = [aliases.get(v.strip().lower(), v.strip().lower()) for v in next(reader, [])]
    if len(headers) != len(set(headers)):
        raise ValueError
    cols = [headers.index(k) for k in ("query", "clicks", "impressions")]
    rows = []
    seen = set()
    for record in reader:
        if not record:
            continue
        if len(record) != len(headers) or len(rows) >= 50000:
            raise ValueError
        query, clicks, impressions = (record[i].strip() for i in cols)
        if (not query or len(query) > 512 or query in seen or not clicks.isdecimal()
                or not impressions.isdecimal() or not 0 <= int(clicks) <= int(impressions) <= 10**12):
            raise ValueError
        seen.add(query)
        rows.append((query, int(clicks), int(impressions)))
    total = sum(n for _, _, n in rows)
    hits = sum(c for _, c, _ in rows)
    if not total:
        raise ValueError
    baseline = hits / total
    ordered = []
    for query, c, n in rows:
        p = c / n if n else 0
        z = 1.96
        upper = ((p + z*z/(2*n) + z*sqrt((p*(1-p)+z*z/(4*n))/n)) / (1+z*z/n)) if n else 1
        ordered.append((upper < baseline, n, query, c, p))
    ordered.sort(key=lambda x: (-int(x[0]), -x[1], x[2]))
    return dict(version=1, domain=host, observed=datetime.now(timezone.utc).isoformat(),
                engine=engine, period=[start, end], scope=scope.strip(), clicks=hits, impressions=total,
                ctr=round(100*baseline, 2), queries=len(rows), flagged=sum(x[0] for x in ordered),
                results=[dict(key="queries", source=engine, state="Imported",
                              rows=[[q, c, n, f"{p:.2%}" if n else "—", "Review" if low else "—"]
                                    for low, n, q, c, p in ordered])])
