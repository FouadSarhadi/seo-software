"""Turn observed crawl evidence into suggestion cards an operator can dispute.

A card is only ever built from something the crawl actually observed. An internal link
whose destination was never fetched produces no 404 card, because checks.py only emits
``broken-links`` when the target was observed returning an error status.
"""
import json
from hashlib import sha256
from pathlib import Path


def _fingerprint(*parts):
    return sha256("|".join(parts).encode("utf-8")).hexdigest()[:16]


def _link_cards(rows):
    cards = []
    for row in rows:
        if row.get("check") != "broken-links" or row.get("observation") != "observed-http-error":
            continue
        target = str(row.get("target") or "")
        source_url = str(row.get("url") or "")
        status = str(row.get("value") or "an error status")
        cards.append({
            "key": f"link.broken::{source_url}::{target}", "kind": "Broken internal link",
            "rule_id": "link.broken", "rule": "broken-links · observed-http-error",
            "entities": [source_url, target],
            "facts": [f"{source_url} links to {target}",
                      f"The destination was observed returning {status} in this crawl."],
            "uncertainty": ("The status was observed once, at crawl time. The destination may have "
                            "changed since, and the link may point at an error page on purpose."),
            "alternatives": ["Restore the destination", "Point the link at a live page",
                             "Leave it if that error response is intended"],
            "next_check": ("Open the destination and confirm whether the link should resolve. The crawler "
                           "reports only what it observed."),
            "fingerprint": _fingerprint("link.broken", source_url, target, status),
        })
    return cards


def _finding_cards(findings):
    cards = []
    for finding in findings:
        rule = str(finding.get("rule") or "")
        urls = [str(item) for item in (finding.get("urls") or [])]
        detail = str(finding.get("detail") or "")
        if rule == "seo.noindex" and urls:
            cards.append({
                "key": f"seo.noindex::{urls[0]}", "kind": "Noindex needs confirmation",
                "rule_id": "seo.noindex", "rule": "seo.noindex", "entities": urls[:1],
                "facts": [f"{urls[0]} asks search engines not to index it.",
                          f"Reason recorded: {detail or 'not stated'}."],
                "uncertainty": ("A crawl cannot tell whether exclusion is deliberate; many pages are "
                                "excluded on purpose."),
                "alternatives": ["Keep it out of search results", "Allow indexing if the page should rank"],
                "next_check": "Confirm ranking intent before changing any robots directive.",
                "fingerprint": _fingerprint("seo.noindex", urls[0], detail),
            })
        elif rule == "content.overlap" and len(urls) >= 2:
            cards.append({
                "key": f"content.overlap::{urls[0]}::{urls[1]}", "kind": "Possible overlap pair",
                "rule_id": "content.overlap", "rule": "content.overlap", "entities": urls[:2],
                "facts": [f"{urls[0]} and {urls[1]} share content signals.",
                          f"Trigger: {detail or 'not stated'}."],
                "uncertainty": "Similar text does not prove the two pages target the same search intent.",
                "alternatives": ["Merge them", "Differentiate their intent", "Canonicalise one to the other"],
                "next_check": ("Compare the queries both pages earn before deciding. Overlap alone is not "
                               "proof of competition."),
                "fingerprint": _fingerprint("content.overlap", urls[0], urls[1], detail),
            })
    return cards


def _load(path, key):
    if not path.exists():
        return []
    payload = json.loads(path.read_text(encoding="utf-8"))
    if isinstance(payload, dict):
        return payload.get(key) or []
    return payload or []


def build_suggestions(directory, limit=40):
    """Suggestion cards for one run, newest evidence only, deduplicated by key."""
    directory = Path(directory)
    cards = _link_cards(_load(directory / "checks.json", "rows"))
    cards += _finding_cards(_load(directory / "findings.json", "findings"))
    seen, unique = set(), []
    for card in cards:
        if card["key"] in seen:
            continue
        seen.add(card["key"])
        unique.append(card)
    unique.sort(key=lambda card: (card["kind"], card["entities"][0] if card["entities"] else ""))
    return unique[:limit]
