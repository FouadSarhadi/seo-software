"""Site Audit portfolio, comparisons, filters and local decisions for the Studio views."""

from collections import Counter, defaultdict
import json
from urllib.parse import urlsplit

from fastapi import HTTPException
from fastapi.responses import RedirectResponse

from seo_analysis.research.audit_analysis import analyze
from seo_analysis.research.audit_priority import enrich, outcomes
from seo_analysis.research.audit_help import CHECKS, SEVERITIES
from seo_analysis.research.audit_duplicates import usable
from seo_analysis.research.owned import mapping
from seo_analysis.research.performance import metrics
from seo_analysis.ui.dashboard import snapshot_bytes, parse_snapshot, catalog, FILE
from seo_analysis.ui.keyword_routes import table_export
from seo_analysis.ui.audit_workspace import audit_scope
from seo_analysis.ui.seo_reports import report_url
from seo_analysis.research import render_comparison as dom

ACTIONS = ("hide", "unhide", "exclude", "include", "task")
TITLES = {"Errors": "Error", "Warnings": "Warning", "Notices": "Notice"}
THEMES = (
    "AI Search",
    "Crawlability",
    "Content",
    "Meta tags",
    "Internal linking",
    "HTTPS",
    "Performance",
    "Markup",
    "Other",
)


def choices(history, project):
    """Preferences live in the project database. Never rewrite archived evidence."""
    with history.transaction() as db:
        if not db.execute(
            "SELECT 1 FROM sqlite_master WHERE type='table' AND name='audit_preferences'"
        ).fetchone():
            return set(), set()
        prefs = list(
            db.execute(
                "SELECT rule,item,fingerprint FROM audit_preferences WHERE project=?",
                (project,),
            )
        )
    return {r for r, k, f in prefs if not k}, {(r, k, f) for r, k, f in prefs if k}


def _preference(history, project, rule, key, fingerprint, remove):
    with history.transaction() as db:
        db.execute("""CREATE TABLE IF NOT EXISTS audit_preferences(
            project TEXT NOT NULL REFERENCES projects(name) ON DELETE CASCADE,
            rule TEXT NOT NULL, item TEXT NOT NULL, fingerprint TEXT NOT NULL,
            PRIMARY KEY(project,rule,item))""")
        if remove:
            db.execute(
                "DELETE FROM audit_preferences WHERE project=? AND rule=? AND item=?",
                (project, rule, key),
            )
        else:
            db.execute(
                """INSERT INTO audit_preferences VALUES (?,?,?,?)
                        ON CONFLICT(project,rule,item) DO UPDATE SET fingerprint=excluded.fingerprint""",
                (project, rule, key, fingerprint),
            )


def decision(history, project, rid, report, fields):
    rule = fields.get("rule", "")
    group = report["raw"].get(rule)
    op = fields["op"]
    if not group:
        raise HTTPException(400, "Choose a check from this project and crawl.")
    params = dict(project=project, audit=rid, section="detail", rule=rule)
    if op in ("exclude", "include"):
        _preference(history, project, rule, "", "", op == "include")
    else:
        key = fields.get("item", "")
        row = next((r for r in group["rows"] if r["key"] == key), None)
        if not row:
            raise HTTPException(400, "Choose an affected URL from this check.")
        if op == "task":
            if not any(
                t["rule"] == rule and t["page_key"] == row["url"]
                for t in history.tasks(project)
            ):
                history.save_task(
                    project,
                    rule,
                    row["url"],
                    action="task",
                    title=group["check"].title,
                    note=group["check"].fix,
                    criterion="Repeat this check on the same URL.",
                    baseline_run=rid,
                    baseline_fingerprint=row["page"].fingerprint
                    if row["page"]
                    else row["fingerprint"],
                )
            params["sent"] = "1"
        else:
            _preference(history, project, rule, key, row["fingerprint"], op == "unhide")
    return RedirectResponse(report_url("site-audit", **params), 303)


def evidence(ref, artifact):
    if "site_access.json" not in ref["manifest"]["artifacts"]:
        return {}
    try:
        value = json.loads(artifact(ref, "site_access.json").read_text("utf8"))
        if value.get("schema_version") == 1 and isinstance(value.get("guide"), dict):
            return value
    except (OSError, ValueError, AttributeError, HTTPException):
        pass
    return {}


def safe_address(url):
    try:
        parts = urlsplit(url)
        return bool(
            parts.scheme in ("http", "https")
            and parts.hostname
            and not parts.username
            and not parts.password
            and not any(c.isspace() for c in url)
        )
    except (TypeError, ValueError):
        return False


def site_clicks(history, project, detail, artifact, wanted):
    """Use the latest matching complete Web snapshot with daily page data only."""
    targets = history.targets(project)
    bound = history.google_connection(project, "gsc")
    for rid, item in catalog(history, project).items():
        if not item["native"] or item["status"] != "succeeded" or not item["property"]:
            continue
        if mapping(targets, item["property"], bound) != "Matches project website":
            continue
        try:
            ref = detail(rid)
            data = parse_snapshot(snapshot_bytes(ref, FILE, artifact)[0], ref)
            meta = data["source"]
            if (
                meta.get("partial")
                or meta.get("capped")
                or meta.get("search_type") != "web"
                or not meta.get("observed")
                or not meta.get("period_start")
            ):
                continue
            matched = defaultdict(dict)
            ambiguous = set()
            for r in data.get("pages", []):
                url = r.get("url")
                day = r.get("date")
                if (
                    (wanted is not None and url not in wanted)
                    or not day
                    or not meta["period_start"] <= day <= meta["observed"]
                ):
                    continue
                if day in matched[url]:
                    ambiguous.add(url)
                matched[url][day] = r
            if matched:
                return dict(
                    source=rid,
                    daily={
                        u: days for u, days in matched.items() if u not in ambiguous
                    },
                    start=meta["period_start"],
                    end=meta["observed"],
                    values={
                        u: metrics(list(items.values()))
                        for u, items in matched.items()
                        if u not in ambiguous
                    },
                )
        except (HTTPException, KeyError, TypeError, ValueError, OSError):
            continue
    return {}


def priority_pages(traffic, source, count=500):
    """Only rank URLs. Discovery still requires a public sitemap match."""
    root = urlsplit(source)
    ranked = sorted(
        traffic.get("values", {}).items(),
        key=lambda item: (
            -(item[1].get("clicks") or 0),
            -(item[1].get("impressions") or 0),
            item[0],
        ),
    )
    return tuple(
        url
        for url, metrics in ranked
        if metrics.get("clicks")
        and safe_address(url)
        and url != source
        and urlsplit(url)[:2] == root[:2]
        and not urlsplit(url).query
        and not urlsplit(url).fragment
    )[:count]


def _scope_key(manifest, *, trend=False):
    p = manifest["parameters"]
    return (
        *audit_scope(manifest),
        p.get("limit"),
        p.get("max_depth"),
        p.get("robots"),
        p.get("user_agent"),
        p.get("check_guide", False),
        bool(p.get("priority_source")) if trend else p.get("priority_source", ""),
        p.get("expand", False),
        p.get("render_limit", 0),
    )


def compatible(current, previous):
    return _scope_key(current) == _scope_key(previous)


def coverage(report):
    return {
        k: report[k]
        for k in (
            "health",
            "ai_health",
            "errors",
            "warnings_count",
            "notices",
            "crawlability",
            "https",
            "findings",
        )
    }


def summarize(summary, report):
    summary.update(coverage(report))
    if summary["limited"] and summary["health"] == 100:
        summary["health"] = None
    return summary


def _timeline(items, current, detail, artifact, read, report, excluded):
    result = []
    ref = detail(current)
    matched = _scope_key(ref["manifest"], trend=True)
    start = next(i for i, r in enumerate(items) if r["id"] == current)
    for item in items[start:]:
        rid = item["id"]
        if rid != current and item["status"] not in ("succeeded", "partial"):
            continue
        try:
            ref = detail(rid)
            if _scope_key(ref["manifest"], trend=True) != matched:
                continue
            if rid == current:
                data = report
            else:
                data = analyze(
                    read(items, rid), evidence(ref, artifact), excluded=excluded
                )
            if not data["page_state"]:
                continue
            manifest = ref["manifest"]
            limit = manifest["parameters"].get("limit")
            observed = len(data["page_state"])
            limited = (
                item["status"] != "succeeded"
                or bool(limit and observed >= limit)
                or ((manifest.get("counts") or {}).get("discovered") or 0) > observed
            )
            metrics_row = summarize(dict(limited=limited), data)
            stamp = item["started"]
            result.append(
                dict(
                    id=rid,
                    started=stamp,
                    pages=len(data["page_state"]),
                    issues={
                        g["rule"]: {r["key"] for r in g["rows"]} for g in data["active"]
                    },
                    urls=set(data["page_state"]),
                    scores=data["page_scores"],
                    **metrics_row,
                )
            )
        except (OSError, ValueError, KeyError, HTTPException):
            continue
        if len(result) == 12:
            break
    return result


def _page(rows, args):
    count = args.get("size", "10")
    size = int(count) if count in ("10", "25", "50", "100") else 10
    last = max(1, (len(rows) + size - 1) // size)
    raw = args.get("page", "1")
    current = min(max(1, int(raw)), last) if raw.isdecimal() and len(raw) <= 7 else 1
    return dict(
        slice_rows=rows[(current - 1) * size : current * size],
        current=current,
        size=size,
        last=last,
        total=len(rows),
    )


def _token_filter(groups, topic):
    return [
        g
        for g in groups
        if not topic
        or (g["check"].ai if topic == "AI Search" else g["check"].category == topic)
    ]


def _share_rows(report, groups=None):
    for group in report["active"] if groups is None else groups:
        for r in group["rows"]:
            if not r["hidden"]:
                yield group, r


def _download(rid, rows, kind, traffic):
    if kind not in ("csv", "xlsx"):
        raise HTTPException(400, "Choose CSV or Excel.")
    return table_export(
        "site-audit",
        [
            "Audit",
            "Rule",
            "Severity",
            "Issue",
            "URL",
            "HTTP status",
            "Priority",
            "Commercial signal",
            "Likely template",
            "Source first HTTP",
            "Source final URL",
            "Destination",
            "Anchor",
            "Observed",
            "Status",
            "Details",
            "How to fix",
            "GSC clicks",
            "GSC impressions",
            "GSC start",
            "GSC end",
            "Redirect or canonical URL",
            "Destination GSC clicks",
            "Destination GSC impressions",
        ],
        (
            [
                rid,
                g["rule"],
                TITLES[g["check"].severity],
                g["check"].title,
                r["url"],
                r["status"],
                r["priority"],
                r["commercial"],
                r["cluster"]["label"] if r["cluster"] else "",
                r["page"].first_status if r["page"] else None,
                r["page"].final_url if r["page"] else None,
                r["target"],
                r["anchor"],
                r["page"].observed_at if r["page"] else "",
                r.get("state", ""),
                r["detail"],
                g["check"].fix,
                traffic.get("values", {}).get(r["url"], {}).get("clicks"),
                traffic.get("values", {}).get(r["url"], {}).get("impressions"),
                traffic.get("start"),
                traffic.get("end"),
                r["comparison_url"],
                traffic.get("values", {}).get(r["comparison_url"], {}).get("clicks"),
                traffic.get("values", {})
                .get(r["comparison_url"], {})
                .get("impressions"),
            ]
            for g, r in rows
        ),
        kind,
    )


def build_view(ctx, args, history, project, items, audit, detail, artifact, read):
    """All drill-downs are rebuilt from the selected project's selected run."""
    section = ctx["section"]
    rid = ctx["rid"]
    excluded, hidden = choices(history, project)
    ref = detail(rid)
    raw = evidence(ref, artifact)
    report = analyze(audit, raw, excluded=excluded, hidden=hidden)
    summarize(ctx["selected_audit"], report)
    history_rows = _timeline(items, rid, detail, artifact, read, report, excluded)
    previous = history_rows[1] if len(history_rows) > 1 else None
    for group in report["groups"]:
        rule = group["rule"]
        prior = previous["issues"].get(rule, set()) if previous else set()
        count = 0
        for row in group["rows"]:
            # A URL that was outside the earlier sample is not a newly introduced error.
            row["state"] = (
                "Seen before"
                if row["key"] in prior
                else "First seen"
                if not previous or row["url"] not in previous["urls"]
                else "New to sample"
            )
            if row["state"] == "New to sample":
                count += 1
        group["new"] = count
    source = urlsplit(audit.site)
    root = f"{source.scheme}://{source.netloc}"
    sticky = {
        k: args.get(k, "")
        for k in (
            "q",
            "severity",
            "theme",
            "show",
            "target",
            "hidden",
            "audit_sort",
            "size",
            "page",
            "status",
            "agent",
            "branch",
            "cluster",
            "discovery",
        )
    }
    query = sticky["q"] = sticky["q"].strip()[:250]
    severity = sticky["severity"] if sticky["severity"] in SEVERITIES else ""
    theme = sticky["theme"] if sticky["theme"] in THEMES else ""
    show = sticky["show"] if sticky["show"] in ("all", "excluded") else ""

    def nav(**updates):
        state = dict(
            sticky, project=project, audit=rid, section=section, rule=ctx["rule"]
        )
        state["page"] = 1
        return report_url("site-audit", **(state | updates))

    groups = [
        g
        for g in report["groups"]
        if (
            g["excluded"]
            if show == "excluded"
            else not g["excluded"] and (show == "all" or g["count"])
        )
    ]
    if query and section == "issues":
        groups = [
            g
            for g in groups
            if any(
                query.casefold() in s.casefold()
                for s in (
                    g["check"].title,
                    g["rule"],
                    g["check"].category,
                    g["check"].unit + "s " + g["check"].title,
                )
            )
        ]
    themed = _token_filter(groups, theme)
    type_counts = Counter(g["check"].severity for g in themed)
    type_counts["All"] = len(themed)
    by_severity = [g for g in groups if not severity or g["check"].severity == severity]
    theme_counts = {t: len(_token_filter(by_severity, t)) for t in THEMES}
    theme_counts["All"] = len(by_severity)
    scoped = _token_filter(by_severity, theme)
    ctx.update(
        sa=report,
        severities=SEVERITIES,
        singular=TITLES,
        filters=sticky,
        nav=nav,
        site_host=source.netloc or audit.site,
        site_root=root,
        robots_note=raw.get("robots", ""),
        previous=previous,
        timeline=history_rows,
        topic_counts=theme_counts,
        group_counts=type_counts,
        issue_sections=[
            (s, [g for g in scoped if g["check"].severity == s]) for s in SEVERITIES
        ],
        current_theme=theme,
        current_severity=severity,
        current_show=show,
        valid_url=safe_address,
        all_checks=CHECKS,
        all_pages=audit.pages,
        excluded=excluded,
    )
    traffic = {}
    if section in (
        "overview",
        "issues",
        "detail",
        "pages",
        "statistics",
        "progress",
    ) or args.get("export"):
        wanted = {p.url for p in audit.pages}
        for group in report["groups"]:
            for row in group["rows"]:
                page = row["page"]
                destination = ""
                if page and not row["target"]:
                    if page.redirect_count:
                        destination = page.final_url
                    elif group["rule"] == "seo.canonical" and len(page.canonicals) == 1:
                        destination = page.canonicals[0]
                row["comparison_url"] = (
                    destination
                    if destination != row["url"] and safe_address(destination)
                    else ""
                )
                if row["comparison_url"]:
                    wanted.add(row["comparison_url"])
        traffic = site_clicks(history, project, detail, artifact, wanted)
    enrich(report, audit.pages, traffic)
    if section == "progress":
        ctx["outcomes"] = outcomes(history_rows, traffic)
    for _, section_groups in ctx["issue_sections"]:
        section_groups.sort(key=lambda g: (-g["priority"], -g["count"]))
    ctx["traffic"] = traffic
    outgoing = list(_share_rows(report, scoped if section == "issues" else None))
    if section == "detail":
        group = report["raw"].get(ctx["rule"])
        if not group:
            raise HTTPException(404, "Unknown issue in this audit.")
        matches = group["rows"]
        if sticky["cluster"]:
            matches = [
                r
                for r in matches
                if r["cluster"] and r["cluster"]["id"] == sticky["cluster"]
            ]
        if sticky["target"]:
            matches = [r for r in matches if r["target"] == sticky["target"]]
        if query:
            matches = [
                r
                for r in matches
                if any(
                    query.casefold() in s.casefold()
                    for s in (
                        r["url"],
                        r["target"],
                        r["anchor"] or "",
                        r["comparison_url"],
                        str(r["status"] or ""),
                    )
                )
            ]
        sort = sticky["audit_sort"]
        if sort in ("", "priority"):
            matches = sorted(matches, key=lambda r: (-r["priority"], r["url"]))
        elif sort == "clicks":
            matches.sort(
                key=lambda r: (
                    traffic.get("values", {}).get(r["url"], {}).get("clicks") or 0
                ),
                reverse=True,
            )
        elif sort == "http":
            matches.sort(key=lambda r: r["status"] or 0, reverse=True)
        elif sort == "recent":
            matches.sort(
                key=lambda r: r["page"].observed_at if r["page"] else "", reverse=True
            )
        else:
            matches = sorted(
                matches, key=lambda r: r["url"], reverse=sort == "descending"
            )
        visible = [r for r in matches if r["hidden"] == (sticky["hidden"] == "1")]
        outgoing = [(group, r) for r in visible]
        tasks = {(r["rule"], r["page_key"]) for r in history.tasks(project)}
        ctx.update(
            detail_group=group,
            task_keys=tasks,
            filtered_count=len(matches),
            hid_count=sum(1 for r in matches if r["hidden"]),
            **_page(visible, args),
        )
    if args.get("export"):
        picks = set(args.getlist("pick"))
        if picks:
            outgoing = [(g, r) for g, r in outgoing if r["key"] in picks]
            if len(outgoing) != len(picks):
                raise HTTPException(400, "Select rows from the current filter.")
        return _download(rid, outgoing, args["export"], traffic)
    if section == "pages" and not ctx["rule"]:
        chosen = list(audit.pages)
        if sticky["discovery"] == "orphans":
            chosen = [p for p in chosen if report["discovery"][p.url]["orphan"]]
        elif sticky["discovery"] == "outside":
            chosen = [p for p in chosen if p.listed is False]
        if query:
            chosen = [
                p
                for p in chosen
                if query.casefold() in (p.url + " " + p.title).casefold()
            ]
        if sticky["status"]:
            chosen = [
                p for p in chosen if report["page_state"].get(p.url) == sticky["status"]
            ]
        if sticky["agent"]:
            chosen = [
                p
                for p in chosen
                if p.agent_access.get(sticky["agent"], {}).get("allowed") is False
            ]
        if sticky["branch"]:
            chosen = [
                p for p in chosen if urlsplit(p.url).path.startswith(sticky["branch"])
            ]
        sort = sticky["audit_sort"]
        if sort == "http":
            chosen.sort(key=lambda p: p.status or 0, reverse=True)
        elif sort == "depth":
            chosen.sort(key=lambda p: p.depth if p.depth is not None else 1_000_000)
        elif sort == "clicks":
            chosen.sort(
                key=lambda p: (
                    traffic.get("values", {}).get(p.url, {}).get("clicks") or 0
                ),
                reverse=True,
            )
        else:
            chosen.sort(key=lambda p: p.url, reverse=sort == "descending")
        if args.get("page_export"):
            return table_export(
                "audit-pages",
                [
                    "Audit",
                    "URL",
                    "HTTP",
                    "Discovery",
                    "Sample inlinks",
                    "Possible orphan",
                    "In observed sitemap",
                    "Health",
                    "First HTTP",
                    "Final URL",
                    "Group",
                    "Depth",
                    "Title",
                    "Observed",
                    "GSC clicks",
                    "GSC impressions",
                ],
                (
                    [
                        rid,
                        p.url,
                        p.status,
                        p.method,
                        report["discovery"][p.url]["inbound"],
                        str(report["discovery"][p.url]["orphan"]),
                        str(p.listed) if p.listed is not None else "",
                        report["page_scores"].get(p.url),
                        p.first_status,
                        p.final_url,
                        report["page_state"][p.url],
                        p.depth,
                        p.title,
                        p.observed_at,
                        traffic.get("values", {}).get(p.url, {}).get("clicks"),
                        traffic.get("values", {}).get(p.url, {}).get("impressions"),
                    ]
                    for p in chosen
                ),
                args["page_export"],
            )
        ctx.update(page_rows=chosen, **_page(chosen, args))
    if section == "statistics":
        branches = Counter()
        for p in audit.pages:
            parts = urlsplit(p.url).path.strip("/").split("/")
            if len(parts) > 1:
                branches["/" + parts[0] + "/"] += 1
        ctx.update(
            branches=branches.most_common(),
            slow_pages=sorted(
                (p for p in audit.pages if p.header_ms is not None),
                key=lambda p: p.header_ms,
                reverse=True,
            )[:20],
        )
    if section == "javascript":
        rendered = {}
        available = {p.url: p for p in audit.pages if usable(p)}
        for item in history.list_runs(project, archived=False):
            if item["tool"] != dom.TOOL or item["status"] != "succeeded":
                continue
            document = detail(item["id"])
            params = document["manifest"]["parameters"]
            url = params.get("url")
            if params.get("audit") != rid or url not in available or url in rendered:
                continue
            capture = json.loads(artifact(document, dom.FILE).read_text("utf8"))
            rendered[url] = dom.comparison(capture, available[url])
        for url, p in available.items():
            if url not in rendered and p.browser.get("observed"):
                rendered[url] = dom.comparison(p.browser, p)
        ctx.update(js_pages=available, js_results=rendered)
    return None
