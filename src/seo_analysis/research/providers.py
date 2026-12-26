"""Offline adapters. No network client or provider credentials are needed here."""
import csv
from datetime import datetime, timezone
from hashlib import sha256
from io import StringIO
from urllib.parse import parse_qsl, urlsplit
import json
import re

from seo_analysis.research.competitive import target as domain
from seo_analysis.research.discovery import parse
from seo_analysis.research.observation_bundle import Capture, ObservationBundle, payload_digest


def _text(value):
    if not isinstance(value, str) or not value.strip() or any(ord(c) < 32 for c in value):
        raise ValueError("Invalid text.")
    return value


def _capture(item, market, language, device):
    meta, params = item["search_metadata"], item["search_parameters"]
    if ("error" in item or meta["status"] != "Success" or params["engine"] != "google"
            or str(params.get("start", 0)) != "0" or params.get("tbm") or params.get("udm")
            or params.get("location") or params.get("uule") or params.get("lat") or params.get("lon")
            or _text(params["gl"]).upper() != market or _text(params["hl"]).lower() != language
            or params["device"] != device):
        raise ValueError("Check search type, status and scope.")
    time = datetime.fromisoformat(_text(meta["created_at"]).removesuffix(" UTC") +
                                  ("+00:00" if meta["created_at"].endswith(" UTC") else ""))
    if time.tzinfo is None or time > datetime.now(timezone.utc):
        raise ValueError("Invalid time.")
    organic = item["organic_results"]
    if not isinstance(organic, list) or not 1 <= len(organic) <= 1000:
        raise ValueError("Missing or oversized organic block.")
    results = [dict(kind="organic", id=f"o{row['position']}", rank=row["position"],
                    title=row.get("title", ""), url=_text(row["link"])) for row in organic]
    for result in results:
        url = urlsplit(result["url"])
        if any(name.lower() in {"api_key", "apikey", "access_token", "authorization", "password", "token"}
               for name, value in parse_qsl(url.query, keep_blank_values=True)):
            raise ValueError("Remove private URLs before import.")
    results.sort(key=lambda result: result["rank"])
    depth = results[-1]["rank"]
    complete = depth == len(results)
    return Capture(id=meta["id"], query=_text(params["q"]), engine="Google",
                   observed_at=time.astimezone(timezone.utc), language=language, device=device,
                   requested_market=market, effective_market=market, depth=depth, results=results,
                   status="complete" if complete else "partial",
                   reason=None if complete else "Gaps in reported organic positions")


def read_serpapi(raw, market, language, device, target):
    """Use only the operator-confirmed country-level scope. Never infer defaults."""
    if (not re.fullmatch("[A-Z]{2}", market) or not re.fullmatch("[a-z]{2,3}(-[a-z0-9]{2,8})*", language)
            or device not in ("desktop", "mobile", "tablet")):
        raise ValueError("Check market, language and device.")
    items = json.loads(raw.decode("utf-8-sig"))
    if isinstance(items, dict):
        items = [items]
    if not isinstance(items, list) or not 1 <= len(items) <= 500:
        raise ValueError("Expected 1 to 500 searches.")
    captures, blocks, seen = [], {}, set()
    # Stable replay even when an export lists the same searches in a different order.
    for item in sorted(items, key=lambda x: x["search_metadata"]["id"]):
        capture = _capture(item, market, language, device)
        day = capture.observed_at.date().isoformat()
        if (day, capture.query) in seen:
            raise ValueError("Duplicate query on one day.")
        seen.add((day, capture.query))
        captures.append(capture)
        if day not in blocks and len(blocks) >= 31:
            raise ValueError("Limit each import to 31 distinct UTC dates.")
        if day not in blocks:
            blocks[day] = StringIO()
            csv.writer(blocks[day]).writerow(["parent", "child", "surface", "state"])
        writer = csv.writer(blocks[day])
        for field, surface, key in (("related_searches", "related", "query"),
                                    ("related_questions", "paa", "question")):
            values = item.get(field, [])
            if not isinstance(values, list):
                raise ValueError("Invalid discovery block.")
            if not values:
                writer.writerow([capture.query, "", surface, "empty" if field in item else "missing"])
            for row in values:
                writer.writerow([capture.query, _text(row[key]), surface, "observed"])
    captures.sort(key=lambda c: (c.observed_at, c.id))
    identity = sha256(json.dumps(sorted(c.id for c in captures)).encode()).hexdigest()
    bundle = ObservationBundle(schema_version=1, kind="serp", collector="SerpApi · user-confirmed",
                               collector_version="1", source_run_id=identity, target=domain(_text(target), "domain"),
                               captures_sha256=payload_digest(captures), captures=captures)
    discovery = []
    for day, block in sorted(blocks.items(), reverse=True):
        source = dict(engine="Google", market=market, device=device, language=language, observed=day,
                      provider=bundle.collector)
        discovery.append(dict(source=source, rows=parse(block.getvalue())))
    return bundle, discovery
