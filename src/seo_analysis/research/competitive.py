"""Competitive metrics computed from a single immutable observation corpus."""
from collections import Counter, defaultdict
from datetime import timezone
from hashlib import sha256
import json
from urllib.parse import urlsplit

from seo_analysis.core.urls import url_key
from seo_analysis.research.intelligence import competitor_gaps
from seo_analysis.storage.keyword_store import keyword_key

MODES = {"domain": "Domain + subdomains", "host": "Exact host", "prefix": "URL prefix", "url": "Exact URL"}
FILTERS = ("All", "Shared", "Unique", "Missing", "Weaker", "Stronger", "Untapped")


def snapshot_key(dataset, day, scope):
    return sha256(json.dumps([dataset,day,scope]).encode()).hexdigest()[:20]


def target(value, mode):
    if mode not in MODES or not value.strip() or any(c.isspace() for c in value):
        raise ValueError("Choose a target and scope.")
    raw = value if "://" in value else "https://" + value
    parts = urlsplit(raw)
    if (parts.scheme not in ("http","https") or not parts.hostname or parts.username is not None
            or parts.port == 0 or parts.fragment):
        raise ValueError("Enter a host or HTTP(S) URL without credentials or fragments.")
    canonical = url_key(raw)
    if mode in ("host","domain"):
        if parts.port or parts.path not in ("","/") or parts.query:
            raise ValueError("Use a hostname for domain scope or choose URL scope.")
        return urlsplit(canonical).hostname
    return canonical


def matches(host, url, name, mode):
    if mode == "domain":
        return host == name or host.endswith("." + name)
    if mode == "host":
        return host == name
    return url == name if mode == "url" else url.startswith(name)


def index(bundle):
    groups = defaultdict(lambda: defaultdict(dict))
    excluded = Counter()
    for c in bundle.captures:
        if c.status != "complete":
            excluded[c.status] += 1
        elif c.requested_market != c.effective_market:
            excluded["unverified or fallback market"] += 1
        elif c.device == "unknown" or not c.language:
            excluded["unknown device or language"] += 1
        else:
            scope = (c.engine.casefold(), c.effective_market, c.language.casefold(), c.device, c.depth)
            day = c.observed_at.astimezone(timezone.utc).date().isoformat()
            values = groups[scope][day]
            prior = values.get(c.query)
            if prior:
                excluded["superseded same-day sample"] += 1
            if not prior or (c.observed_at, c.id) > (prior.observed_at, prior.id):
                values[c.query] = c
    return dict(groups), excluded


def classify(ranks):
    own, rivals = ranks[0], ranks[1:]
    labels = []
    if rivals and own and not any(rivals):
        labels.append("Unique")
    if rivals and all(rivals):
        if not own:
            labels.append("Missing")
        else:
            labels.append("Shared")
            if own > max(rivals):
                labels.append("Weaker")
            if own < min(rivals):
                labels.append("Stronger")
    if not own and any(rivals):
        labels.append("Untapped")
    return labels


def analyze(days, day, targets, mode, term="", segment="All", topic="", peer_host=False, target_modes=None):
    if segment not in FILTERS or day not in days:
        raise ValueError("Unknown segment or observation date.")
    domains, pages, topics = defaultdict(set), defaultdict(dict), defaultdict(set)
    modes = target_modes or [mode]+["host" if peer_host else mode]*(len(targets)-1)
    if len(modes)!=len(targets) or modes[0]!=mode or any(m not in MODES for m in modes):
        raise ValueError("Choose one match mode per target.")
    names = [name if targets.count(name)==1 else f"{name} ({MODES[m]})" for name,m in zip(targets,modes)]
    sets = {name:set() for name in names}
    rows, results = [], []
    for query, capture in sorted(days[day].items()):
        if term.casefold() not in query.casefold():
            continue
        tokens = keyword_key(query).split()
        group = tokens[0] if tokens else query
        if topic and group != topic:
            continue
        hits = [[] for _ in targets]
        for r in sorted(capture.results,key=lambda r:r.rank):
            if r.kind != "organic":
                continue
            url = url_key(r.url)
            host = urlsplit(url).hostname
            domains[host].add(query)
            for i, name in enumerate(targets):
                if matches(host,url,name,modes[i]):
                    hits[i].append(r)
                    sets[names[i]].add(query)
                    if i == 0:
                        pages[url].setdefault(query,r.rank)
                        topics[group].add(query)
        ranks = [h[0].rank if h else None for h in hits]
        labels = classify(ranks)
        item = dict(query=query, capture=capture, hits=hits, ranks=ranks, labels=labels, topic=group)
        results.append(item)
        if any(ranks) and (segment == "All" or segment in labels):
            rows.append(item)
    own = sets[names[0]]
    competitors = []
    for host, terms in domains.items():
        if mode in ("domain","host") and matches(host,"",targets[0],mode):
            continue
        shared = len(terms & own)
        competitors.append((host, len(terms), shared))
    competitors.sort(key=lambda t:(-t[2],-t[1],t[0]))
    history = []
    for date, captures in sorted(days.items()):
        common = {r["query"] for r in results} & captures.keys()
        scores = [set() for _ in targets]
        for query in common:
            for r in captures[query].results:
                if r.kind != "organic":
                    continue
                url = url_key(r.url)
                host = urlsplit(url).hostname
                for i,name in enumerate(targets):
                    if matches(host,url,name,modes[i]):
                        scores[i].add(query)
        history.append((date,len(common),[len(s) for s in scores],
                        [len(common & sets[t]) for t in names]))
    comparisons = competitor_gaps(sets,names[0])
    if target_modes:
        for comparison in comparisons:
            comparison["match_mode"] = modes[names.index(comparison["host"])]
    return dict(samples=results, gap_rows=rows, counts=sets, competitors=competitors, host_queries=domains,
                comparisons=comparisons, timeline=history,
                pages=sorted(pages.items(),key=lambda i:(-len(i[1]),i[0])),
                topics=sorted(topics.items(),key=lambda i:(-len(i[1]),i[0])))
