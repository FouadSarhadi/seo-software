"""Shared comparison rules for first-party performance reports."""
from datetime import date, timedelta
from urllib.parse import urlsplit

from seo_analysis.connectors.search_console import _in_property


def contains(property_id, url):
    if not property_id or not url:
        return False
    try:
        return _in_property(url, property_id)
    except (ValueError, TypeError):
        return False


def mapping(targets, prop, bound=None):
    if not prop:
        return "Property unavailable"
    if bound and bound["property_id"] != prop:
        return "Different from connected property"
    if not targets:
        return "No project website to check"
    if any(contains(prop, t["url"]) for t in targets):
        return "Matches project website"
    return "Check website and property scope"


def aligned(meta, ga):
    """A confirmed GA origin must belong to this site's GSC scope, including URL prefixes."""
    origin = ga.get("landing_origin")
    prop = meta.get("property")
    if not prop or not origin:
        return False
    try:
        parts = urlsplit(origin)
        if parts.path not in ("", "/") or parts.query or parts.fragment or parts.username is not None:
            return False
        return contains(prop, origin.rstrip("/") + "/" if prop.startswith("sc-domain:")
                        else origin.rstrip("/") + (urlsplit(prop).path or "/"))
    except ValueError:
        return False


def measured(rows, days):
    return (len(rows) == days and len({r.get("date") for r in rows if r.get("date")}) == days
            and all(r.get("clicks") is not None for r in rows))


def delta(now, before, days, partial=False):
    if not partial and measured(now, days) and measured(before, days):
        return sum(r["clicks"] for r in now) - sum(r["clicks"] for r in before)


def window(data, start=None, end=None):
    """On a full snapshot, compare its last two equal periods, up to 28 days each."""
    meta = data["source"]
    first = meta.get("period_start")
    last = meta.get("observed")
    if not first or not last:
        return None
    left, right = start or first, end or last
    a, b = date.fromisoformat(left), date.fromisoformat(right)
    size = (b-a).days + 1
    if (left, right) == (first, last):
        size = min(28, size // 2)
        a = b - timedelta(days=size-1)
    if size < 1 or (a-date.fromisoformat(first)).days < size:
        return None
    left = a.isoformat()
    prior = (a-timedelta(days=size)).isoformat()
    daily = data.get("daily", [])
    now = [r for r in daily if left <= r["date"] <= right]
    old = [r for r in daily if prior <= r["date"] < left]
    partial = meta.get("partial") or meta.get("capped")
    return dict(start=left, end=right, prior=prior, previous_end=(a-timedelta(days=1)).isoformat(),
                days=size, change=delta(now, old, size, partial),
                current=sum(r["clicks"] for r in now) if measured(now, size) else None,
                previous=sum(r["clicks"] for r in old) if measured(old, size) else None)
