"""Transparent audit triage. No conversion, revenue or causal estimates."""

from collections import defaultdict, Counter
from hashlib import sha256
from math import log1p
from urllib.parse import urlsplit, unquote
from seo_analysis.research.audit_links import links
from seo_analysis.research.audit_duplicates import usable

MODEL = "2.0"
PENALTIES = {
    "seo.missing-meta": 10,
    "performance.slow": 15,
    "markup.invalid": 20,
    "seo.redirect": 20,
    "seo.canonical": 35,
    "seo.noindex": 50,
    "https.mixed": 40,
    "seo.missing-title": 35,
}


def page_score(rules):
    """Overlapping symptoms do not multiply damage. Use the strongest penalty."""
    return 100 - max(
        (
            100
            if severity == "Errors"
            else PENALTIES.get(rule, 25)
            if severity == "Warnings"
            else 0
            for rule, severity in rules
        ),
        default=0,
    )


def commercial(page):
    types = {kind.lower() for item in page.schema for kind in item.get("types", [])}
    if types & {"product", "offer", "service", "softwareapplication"}:
        return "Product or service markup"
    tokens = (
        unquote(urlsplit(page.url).path).lower().replace("-", "/").strip("/").split("/")
    )
    if set(tokens) & {
        "pricing",
        "buy",
        "shop",
        "checkout",
        "products",
        "product",
        "services",
        "service",
        "خرید",
        "قیمت",
        "محصولات",
        "خدمات",
    }:
        return "Commercial URL term"
    return ""


def pattern(page):
    if not usable(page) or not page.layout:
        return ""
    return page.layout + " · " + page.selector


def enrich(report, pages, traffic):
    metrics = traffic.get("values", {})
    by_url = {p.url: p for p in pages}
    inbound = Counter()
    for item in links(pages):
        if item["page"] and item["source"].url != item["page"].url:
            inbound[item["page"].url] += 1
    patterns = {p.url: pattern(p) for p in pages}
    sizes = Counter(patterns.values())
    tags = {p.url: commercial(p) for p in pages}
    maxima = {
        k: max([1] + [m.get(k) or 0 for url, m in metrics.items() if url in by_url])
        for k in ("clicks", "impressions")
    }
    exposure = 0
    weighted = 0
    for url, value in report["page_scores"].items():
        clicks = metrics.get(url, {}).get("clicks") or 0
        exposure += clicks
        weighted += value * clicks
    report.update(
        model=MODEL,
        weighted_health=round(weighted / exposure, 1) if exposure else None,
        measured_clicks=exposure,
    )
    has_link_evidence = sum(1 for p in pages if usable(p) and p.links_complete) >= 2
    discoveries = {}
    for page in pages:
        orphan = bool(
            page.url.rstrip("/")
            != f"{urlsplit(page.url).scheme}://{urlsplit(page.url).netloc}"
        )
        orphan = bool(
            orphan
            and usable(page)
            and not inbound[page.url]
            and (page.listed or page.method == "GSC candidate")
            and has_link_evidence
        )
        discoveries[page.url] = dict(
            method=page.method or "Unknown",
            listed=page.listed,
            inbound=inbound[page.url],
            orphan=orphan,
        )
    report["discovery"] = discoveries
    report["orphans"] = sum(x["orphan"] for x in discoveries.values())
    report["outside"] = sum(p.listed is False for p in pages)
    clusters = []
    for group in report["groups"]:
        buckets = defaultdict(set)
        for row in group["rows"]:
            key = patterns.get(row["url"])
            if key and not row["hidden"]:
                buckets[key].add(row["url"])
        grouped = {}
        for key, members in buckets.items():
            if len(members) < 2:
                continue
            signature = sha256(key.encode()).hexdigest()[:12]
            summary = dict(
                id=signature,
                rule=group["rule"],
                label=key.strip(" |·"),
                count=len(members),
                total=sizes[key],
                rank=0,
                example=min(members),
            )
            grouped[key] = summary
            if not group["excluded"]:
                clusters.append(summary)
        for row in group["rows"]:
            url = row["url"]
            m = metrics.get(url, {})

            def signal(key, weight):
                return round(weight * log1p(m.get(key) or 0) / log1p(maxima[key]))

            tag = tags.get(url, "")
            cluster = grouped.get(patterns.get(url))
            base = {"Errors": 60, "Warnings": 35, "Notices": 10}[
                group["check"].severity
            ]
            if group["rule"] in ("content.low_ratio", "content.title_h1"):
                base = 2
            score = (
                base
                + signal("clicks", 20)
                + signal("impressions", 10)
                + (10 if tag else 0)
            )
            row.update(priority=score, commercial=tag, cluster=cluster)
            if cluster and not row["hidden"]:
                cluster["rank"] = max(cluster["rank"], score)
        group["priority"] = max(
            (r["priority"] for r in group["rows"] if not r["hidden"]), default=0
        )
        group["clusters"] = sorted(
            grouped.values(), key=lambda g: (-g["rank"], -g["count"])
        )
    report["clusters"] = sorted(clusters, key=lambda g: (-g["rank"], -g["count"]))
    report["top"] = sorted(
        (g for g in report["active"] if g["priority"]),
        key=lambda g: (-g["priority"], -g["count"]),
    )[:5]


def outcomes(timeline, traffic):
    """Compare equal complete weeks per URL, skipping the day the repair was observed."""
    from datetime import date, timedelta
    from statistics import median

    daily = traffic.get("daily", {})
    for current, previous in zip(timeline, timeline[1:]):
        if not daily:
            break
        day = date.fromisoformat(current["started"][:10])
        first = day - timedelta(days=7)
        last = day + timedelta(days=7)
        if (
            previous["started"][:10] > first.isoformat()
            or traffic["start"] > first.isoformat()
            or traffic["end"] < last.isoformat()
        ):
            continue
        buckets = {"Improved": [], "Unchanged": [], "Declined": []}
        for url, score in current["scores"].items():
            old = previous["scores"].get(url)
            if old is None:
                continue
            clicks = [
                daily.get(url, {})
                .get((day + timedelta(days=i)).isoformat(), {})
                .get("clicks")
                for i in range(-7, 8)
                if i
            ]
            if None in clicks:
                continue
            name = (
                "Improved"
                if score > old
                else "Declined"
                if score < old
                else "Unchanged"
            )
            buckets[name].append(sum(clicks[7:]) - sum(clicks[:7]))
        if any(buckets.values()):
            return dict(
                first=first,
                last=last,
                date=day,
                prior=previous["started"][:10],
                bands=[
                    (name, len(vals), median(vals) if vals else None)
                    for name, vals in buckets.items()
                ],
            )
    return None
