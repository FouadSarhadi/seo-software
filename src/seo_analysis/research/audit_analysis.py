"""Derive audit cards, check coverage and issue rows from project evidence."""

from collections import Counter, defaultdict
from seo_analysis.research.audit_priority import page_score
from hashlib import sha256
from urllib.parse import urlsplit

from seo_analysis.research.audit_duplicates import usable
from seo_analysis.research.audit_links import links
from seo_analysis.research.audit_schema import observation
from seo_analysis.research.audit_help import (
    ERROR,
    WARNING,
    NOTICE,
    SEVERITIES,
    check_for,
)
from seo_analysis.web.site_access import AGENTS, SEARCH_AGENTS


def percent(passed, total):
    return round(100 * passed / total, 1) if total else None


def digest(text):
    return sha256(text.encode("utf8")).hexdigest()[:24]


def _guide(access):
    state = (access or {}).get("guide", {})
    return dict(url="", status=None, state="unknown") | state


def _metric(score, total, description):
    return dict(
        value=percent(score, total), passed=score, total=total, description=description
    )


def analyze(audit, access=None, *, excluded=frozenset(), hidden=frozenset()):
    """Keep the raw findings immutable. A hidden finding still counts toward health."""
    pages = audit.pages
    guide = _guide(access)
    inspected = [p for p in pages if usable(p)]
    evaluated = Counter()
    rows = defaultdict(dict)
    categories = {}
    broken_in = defaultdict(list)
    blocked = defaultdict(list)
    coverage = Counter()
    for agent, _ in AGENTS:
        for page in pages:
            rule = page.agent_access.get(agent)
            if not isinstance(rule, dict) or not isinstance(rule.get("allowed"), bool):
                continue
            coverage[agent] += 1
            if not rule["allowed"]:
                blocked[agent].append(page.url)

    def add(rule, page, *, note="", category="", target=None, anchor="", item_url=""):
        categories[rule] = category
        url = item_url or page.url
        key = digest(rule + "\n" + url + "\n" + (target.url if target else ""))
        fingerprint = digest(
            key
            + "\n"
            + (page.fingerprint if page else str(guide["status"]))
            + ("\n" + target.fingerprint if target else "")
        )
        rec = dict(
            key=key,
            fingerprint=fingerprint,
            page=page,
            url=url,
            rule=rule,
            status=target.status
            if target
            else page.status
            if page
            else guide["status"],
            target=target.url if target else "",
            anchor=anchor,
            detail=note,
            hidden=(rule, key, fingerprint) in hidden,
        )
        rows[rule].setdefault(key, rec)
        if target:
            broken_in[target.url].append(rec)

    for item in audit.findings:
        for eid in item.evidence_ids:
            page = audit.evidence.get(eid)
            if page:
                add(item.rule, page, note=item.detail, category=item.category)
    for p in pages:
        if all(token in p.agent_access for token in SEARCH_AGENTS):
            evaluated["ai.search_blocked"] += 1
            blocked_search = [
                token
                for token in SEARCH_AGENTS
                if p.agent_access[token].get("allowed") is False
            ]
            if blocked_search:
                add("ai.search_blocked", p, note=", ".join(blocked_search))
        if (
            p.status
            and 100 <= p.status < 600
            and not p.fetch_state.startswith("redirect_blocked")
        ):
            evaluated.update(("crawl.client_error", "crawl.server_error"))
            if 400 <= p.status < 600:
                add("crawl.client_error" if p.status < 500 else "crawl.server_error", p)
        if p.fetch_state not in ("ok", "ok_after_redirect"):
            continue
        evaluated["seo.redirect"] += 1
        for rule in (
            "seo.missing-title",
            "seo.missing-meta",
            "seo.missing-h1",
            "seo.multiple-h1",
            "seo.noindex",
        ):
            evaluated[rule] += 1
        if not usable(p):
            continue
        if p.title and p.h1:
            evaluated["content.title_h1"] += 1
            if " ".join(p.title.casefold().split()) == " ".join(
                p.h1.casefold().split()
            ):
                add("content.title_h1", p, note=p.title)
        if p.html_chars and p.body_chars is not None:
            evaluated["content.low_ratio"] += 1
            ratio = p.body_chars / p.html_chars
            if ratio < 0.1:
                add("content.low_ratio", p, note=f"{100 * ratio:.1f}% main text")
        if p.header_ms is not None:
            evaluated["performance.slow"] += 1
            if p.header_ms > 1000:
                add("performance.slow", p, note=f"{p.header_ms:,} ms")
        if p.mixed_assets is not None and urlsplit(p.url).scheme == "https":
            evaluated["https.mixed"] += 1
            if p.mixed_assets:
                add("https.mixed", p, note=f"{p.mixed_assets} HTTP assets")
        state = observation(p)["status"]
        if state != "Unassessed":
            evaluated["markup.invalid"] += 1
            if state == "Syntax error":
                add("markup.invalid", p)
    if guide["state"] in ("missing", "review", "found"):
        evaluated.update(("ai.llms_missing", "ai.llms_review"))
        if guide["state"] != "found":
            add("ai.llms_" + guide["state"], None, item_url=guide["url"])
    for item in links(pages):
        if item["status"] in ("HTTP error", "Direct", "Redirect"):
            evaluated["links.broken"] += 1
        if item["status"] == "HTTP error":
            add(
                "links.broken",
                item["source"],
                target=item["page"],
                anchor=item["detail"].get("anchor", ""),
            )

    issue_groups = {}
    severity = Counter()
    by_url = defaultdict(set)
    ai_count = 0
    for rule in sorted(set(rows) | set(evaluated)):
        check = check_for(rule, categories.get(rule, ""))
        occurrences = list(rows[rule].values())
        suppressed = rule in excluded
        count = len(occurrences)
        successes = (
            evaluated[rule] - count
            if evaluated[rule] >= count and evaluated[rule]
            else None
        )
        issue_groups[rule] = dict(
            rule=rule,
            check=check,
            rows=occurrences,
            count=count,
            successes=successes,
            excluded=suppressed,
            hidden=sum(1 for r in occurrences if r["hidden"]),
        )
        if suppressed or not count:
            continue
        severity[check.severity] += count
        if check.ai:
            ai_count += count
        for r in occurrences:
            if r["page"]:
                by_url[r["url"]].add(check.severity)
    order = sorted(
        issue_groups.values(),
        key=lambda g: (SEVERITIES.index(g["check"].severity), -g["count"], g["rule"]),
    )
    active = [g for g in order if g["count"] and not g["excluded"]]
    page_state = {}
    mix = Counter()
    statuses = Counter()
    depths = Counter()
    scores = {}
    penalties=defaultdict(list)
    for group in active:
        for row in group["rows"]:
            penalties[row["url"]].append((group["rule"], group["check"].severity))
    for p in pages:
        severities = by_url[p.url]
        if p.fetch_state in ("robots_disallowed", "redirect_blocked_robots"):
            state = "Blocked"
        elif (p.status or 0) >= 400 or p.fetch_state == "fetch_error":
            state = "Broken"
        elif p.redirect_count or p.redirect_to or p.fetch_state.startswith("redirect_"):
            state = "Redirects"
        elif not usable(p):
            state = "Unassessed"
        else:
            state = "Have issues" if severities else "Healthy"
        page_state[p.url] = state
        mix[state] += 1
        statuses[p.status_text] += 1
        depths[str(p.depth) if p.depth is not None else "Unknown"] += 1
        if state in ("Healthy", "Have issues", "Broken", "Redirects") and p.status:
            scores[p.url]=page_score(penalties[p.url])
    bots = [
        dict(
            name=name,
            description=description,
            tested=coverage[name],
            urls=blocked[name],
            count=len(blocked[name]) if coverage[name] else None,
        )
        for name, description in AGENTS
    ]
    # Fixed readiness tests, restricted to the same sample. Do not count training permissions.
    checks = []
    if pages and all(coverage[name] == len(pages) for name in SEARCH_AGENTS):
        for p in pages:
            allowed = all(p.agent_access[name]["allowed"] for name in SEARCH_AGENTS)
            if p.fetch_state in ("robots_disallowed", "redirect_blocked_robots"):
                if not allowed:
                    checks.append(False)
                continue
            if not p.status or p.fetch_state == "ok_truncated":
                continue
            checks.append(
                allowed
                and usable(p)
                and p.indexability == "indexable"
                and bool(p.title and p.h1 and p.words)
            )
    https = [p for p in pages if p.status]
    available = [
        p
        for p in pages
        if p.status or p.fetch_state in ("robots_disallowed", "redirect_blocked_robots")
    ]
    crawl = sum(1 for p in available if usable(p))
    metrics = dict(
        crawlability=_metric(
            crawl,
            len(available),
            "Direct, complete HTML responses among URLs with a response or robots block.",
        ),
        https=_metric(
            sum(
                urlsplit(p.url).scheme == "https" and not p.mixed_assets for p in https
            ),
            len(https),
            "HTTPS request URLs without observed HTTP assets. This is not a TLS assessment.",
        ),
        performance=_metric(
            sum(p.header_ms <= 1000 for p in inspected if p.header_ms is not None),
            evaluated["performance.slow"],
            "Final response headers received within 1,000 ms. Local sample only.",
        ),
        internal=_metric(
            evaluated["links.broken"] - len(rows["links.broken"]),
            evaluated["links.broken"],
            "Checked internal links without an observed 4XX or 5XX response.",
        ),
        markup=_metric(
            evaluated["markup.invalid"] - len(rows["markup.invalid"]),
            evaluated["markup.invalid"],
            "Evaluated pages without a JSON-LD syntax error. Pages may contain no JSON-LD.",
        ),
    )
    return dict(
        health=percent(sum(scores.values()),100*len(scores)),page_scores=scores,
        scored=len(scores),
        ai_health=percent(sum(checks), len(checks)),
        ai_tested=len(checks),
        ai_passed=sum(checks),
        ai_count=ai_count,
        agents=bots,
        guide=guide,
        metrics=metrics,
        raw=issue_groups,
        groups=order,
        active=active,
        top=active[:5],
        totals=severity,
        page_state=page_state,
        states=mix,
        statuses=statuses,
        depths=depths,
        broken_in=broken_in,
        assessed=len(inspected),
        alternate_pages=sum(bool(p.alternates) for p in inspected),
        alternate_checked=sum(p.markup_complete for p in inspected),
        counts={
            name: sum(1 for g in active if g["check"].severity == name)
            for name in SEVERITIES
        },
        errors=severity[ERROR],
        warnings_count=severity[WARNING],
        notices=severity[NOTICE],
        findings=sum(severity.values()),
        crawlability=metrics["crawlability"]["value"],
        https=metrics["https"]["value"],
    )
