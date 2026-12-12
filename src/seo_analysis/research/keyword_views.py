"""Local keyword discovery and observed campaign rank calculations."""
from collections import Counter, defaultdict
from datetime import date, timedelta, timezone
from math import isfinite
from urllib.parse import urlsplit

from seo_analysis.storage.keyword_store import keyword_key

MODES = ("all", "broad", "phrase", "exact", "related", "questions")
QUESTION_WORDS = {"چگونه", "چرا", "چیست", "چطور", "کدام", "how", "what", "why", "when", "where"}


def _stem(token):
    for suffix in ("های", "ها", "ترین"):
        if token.endswith(suffix) and len(token) > len(suffix) + 2:
            return token[:-len(suffix)]
    return token


def matches(term, seed, mode):
    tokens = keyword_key(term).split()
    wanted = keyword_key(seed).split()
    if mode == "questions" and not ("?" in term or "؟" in term or QUESTION_WORDS.intersection(tokens)):
        return False
    if not wanted:
        return True
    exact = any(tokens[i:i + len(wanted)] == wanted for i in range(len(tokens)))
    if mode == "exact":
        return exact
    if mode == "phrase":
        return Counter(tokens) >= Counter(wanted)
    if mode == "broad":
        return Counter(map(_stem, tokens)) >= Counter(map(_stem, wanted))
    if mode == "related":
        return bool(set(wanted).intersection(tokens)) and not (Counter(tokens) >= Counter(wanted))
    return bool(set(map(_stem, wanted)).intersection(map(_stem, tokens)))


def catalog_rows(source, seed, mode, include, exclude, topic="", bulk=()):
    included, excluded = keyword_key(include), keyword_key(exclude)
    seed_tokens = set(keyword_key(seed).split())
    selected = {keyword_key(value) for value in bulk}
    rows = []
    for row in source["rows"]:
        term = row.get("query")
        if not isinstance(term, str) or not term.strip() or len(term) > 512:
            continue
        normalized = keyword_key(term)
        if (selected and normalized not in selected or not matches(term, seed, mode)
                or included not in normalized or (excluded and excluded in normalized)):
            continue
        group = next((token for token in normalized.split() if token not in seed_tokens), "")
        if topic and group != topic:
            continue
        volume = row.get("volume")
        if isinstance(volume, bool) or not isinstance(volume, (int, float)) or not isfinite(volume) or volume < 0:
            volume = None
        rows.append(dict(term=term, volume=volume, topic=group, row=row["row"]))
    return sorted(rows, key=lambda row: (row["volume"] is None, -(row["volume"] or 0), row["term"], row["row"]))


def campaign_report(config, members, dated_bundles, through):
    campaign_start = date.fromisoformat(config["start"])
    start = max(campaign_start, through - timedelta(days=6))
    # Keep one extra day as a possible comparison baseline.
    baseline = max(campaign_start, start - timedelta(days=1))
    members_by_term = {row["term"]: row for row in members}
    candidates = defaultdict(list)
    for run_id, bundle in dated_bundles:
        if bundle.collector != config["collector"]:
            continue
        for capture in bundle.captures:
            day = capture.observed_at.astimezone(timezone.utc).date()
            if (capture.query not in members_by_term or not baseline <= day <= through
                    or capture.engine.casefold() != config["engine"] or capture.device != config["device"]
                    or (capture.language or "").casefold() != config["language"]
                    or capture.requested_market != config["market"]):
                continue
            candidates[capture.query, day].append((run_id, capture))

    def point(term, day):
        captures = candidates[term, day]
        if not captures:
            return {"status": "Missing", "rank": None}
        compatible = [(rid, c) for rid, c in captures if c.effective_market == config["market"]
                      and c.status in {"complete", "partial"}]
        checked = [(rid, c) for rid, c in compatible if c.status == "complete"]
        rid, capture = max(checked or compatible or captures, key=lambda item: (item[1].observed_at, item[0], item[1].id))
        rank = None
        if capture.status in {"failed", "unsupported"}:
            status = capture.status.capitalize()
        elif capture.effective_market != config["market"]:
            status = "Market unverified" if capture.effective_market is None else "Different market"
        else:
            def is_target(row):
                host = urlsplit(row.url).hostname or ""
                try:
                    return host.rstrip(".").encode("idna").decode().casefold() == config["host"]
                except UnicodeError:
                    return False
            rank = min((row.rank for row in capture.results if row.kind == "organic" and is_target(row)), default=None)
            status = "Partial" if capture.status == "partial" else ("Ranked" if rank is not None else "Outside depth")
        return {"status": status, "rank": rank, "depth": capture.depth,
                "dataset": rid, "capture": capture.id}

    days = [start + timedelta(days=i) for i in range((through - start).days + 1)]
    rows = []
    for member in members:
        active = date.fromisoformat(member["active_from"])
        cells = []
        for day in days:
            current = point(member["term"], day) if day >= active else {"status": "Inactive", "rank": None}
            prior = point(member["term"], day - timedelta(days=1)) if day > active else {}
            if current["status"] == prior.get("status") == "Ranked":
                current["delta"] = prior["rank"] - current["rank"]
            cells.append(current)
        rows.append({"term": member["term"], "cells": cells})
    latest = [row["cells"][-1] for row in rows] if days else []
    completed = [cell for cell in latest if cell["status"] in {"Ranked", "Outside depth"}]
    buckets = Counter((cell["rank"] - 1) // 10 for cell in completed if cell["rank"] is not None)
    return {"days": days, "rows": rows, "expected": sum(cell["status"] != "Inactive" for cell in latest),
            "checked": len(completed), "ranked": sum(cell["rank"] is not None for cell in completed),
            "buckets": [(f"{bucket*10+1}–{bucket*10+10}", count) for bucket, count in sorted(buckets.items())]}
