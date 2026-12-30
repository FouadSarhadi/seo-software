"""Single-origin, bounded discovery for site, sitemap and URL-list inputs."""
import csv
from collections import Counter, deque
from pathlib import Path
from urllib.parse import urldefrag, urljoin, urlsplit

from seo_analysis.core.network import HttpOrigin
from seo_analysis.core.urls import url_key
from seo_analysis.web.sitemap import SitemapEntry, collect


def read_seeds(filename):
    path = Path(filename)
    if path.stat().st_size > 4_000_000:
        raise ValueError("URL list exceeds 4 MB.")
    with path.open(encoding="utf-8-sig", newline="") as stream:
        if path.suffix.lower() == ".csv":
            rows = csv.DictReader(stream)
            field = next((k for k in rows.fieldnames or [] if k.strip().lower() == "url"), None)
            if field is None:
                raise ValueError("URL CSV requires a URL column.")
            values = [row[field] for row in rows]
        else:
            values = list(stream)
    urls = [value.strip() for value in values if value and value.strip()]
    if not urls:
        raise ValueError("URL list is empty.")
    origin = HttpOrigin.from_url(urls[0])
    if any(not origin.allows(url) for url in urls):
        raise ValueError("All seed URLs must belong to the same HTTP origin.")
    return urls


def website_sample(entries, priority, limit):
    """Prioritize high-traffic sitemap URLs, then alternate between child maps."""
    by_url = {entry.url: entry for entry in entries}
    selected = set()
    for url in priority:
        if len(selected) >= limit // 4:
            break
        if url in by_url and url not in selected:
            selected.add(url)
            yield by_url[url]
    buckets = {}
    for entry in entries:
        if entry.url not in selected:
            buckets.setdefault(entry.source, deque()).append(entry)
    pending = deque(buckets.values())
    while pending:
        bucket = pending.popleft()
        yield bucket.popleft()
        if bucket:
            pending.append(bucket)


class Discovery:
    def __init__(self, cfg, fetcher):
        self.cfg = cfg
        self.fetcher = fetcher
        self.queue = deque()
        self.seen = set()
        self.variants = Counter()
        self.skipped = Counter()
        from seo_analysis.web.audit_expansion import Expansion
        self.extra = Expansion()
        self.files = []
        self.warnings = []
        self.follow_links = False
        self.incomplete_maps = False

    def add(self, entry, depth):
        url = urldefrag(entry.url).url
        if not self.fetcher.in_scope(url):
            self.skipped["outside_origin"] += 1
            return
        key = url_key(url)
        if key in self.seen:
            return
        parts = urlsplit(key)
        if len(self.seen) >= self.cfg.limit:
            self.skipped["page_limit"] += 1
            return
        if depth > self.cfg.max_depth:
            self.skipped["depth_limit"] += 1
            return
        if parts.query:
            if self.variants[parts.path] >= self.cfg.max_variants:
                self.skipped["parameter_limit"] += 1
                return
            self.variants[parts.path] += 1
        self.seen.add(key)
        self.queue.append((SitemapEntry(url, entry.lastmod, entry.source, entry.url), depth))

    def discover(self, policy, prompt=None):
        cfg = self.cfg
        if cfg.kind == "urls_file":
            for url in cfg.seeds:
                self.add(SitemapEntry(url, "", cfg.source), 0)
            return
        maps = [cfg.sitemap]
        if cfg.kind == "website":
            maps = list(dict.fromkeys(policy.sitemaps + [
                urljoin(cfg.sitemap, path) for path in cfg.sitemap_paths]))
        declared = set(policy.sitemaps) if cfg.kind == "website" else set()
        balanced = cfg.kind == "website" and cfg.link_crawl
        # Read at least one extra entry so the report can flag a partial inventory.
        capacity = max(10001, cfg.limit + 1)
        max_entries = capacity if cfg.expand else (
            min(capacity, cfg.limit * 12 + 1) if balanced else cfg.limit + 1
        )
        for url in maps:
            if self.queue and url not in declared:
                break
            entries, warnings, files = collect(self.fetcher, url, cfg.skip_sitemap,
                                               max_entries=max_entries, cap=cfg.max_bytes)
            self.warnings.extend(warnings)
            self.files.extend(files)
            if files or url in declared:
                self.incomplete_maps |= any(w.startswith(("cannot read", "malformed", "sitemap nesting", "sitemap queue")) for w in warnings)
            if cfg.expand and len(entries) >= capacity:
                self.extra.truncated=True
            self.extra.listed.update(url_key(entry.url) for entry in entries)
            if balanced and entries:
                self.follow_links = True
                self.add(SitemapEntry(cfg.sitemap, "", "website seed"), 0)
                entries = website_sample(entries, cfg.seeds, cfg.limit)
            for entry in entries:
                self.add(entry, 0)
        if self.queue:
            return
        if cfg.kind == "website":
            use_links = cfg.link_crawl or cfg.expand or (prompt and prompt(
                f"No usable sitemap. Follow internal links (pages {cfg.limit}, depth {cfg.max_depth})? [y/N] "
            ).strip().lower() == "y")
            if use_links:
                self.follow_links = True
                self.add(SitemapEntry(cfg.sitemap, "", "website seed"), 0)
            else:
                destination = self.fetcher.get(cfg.sitemap).external_redirect_origin
                if destination:
                    self.warnings.append(f"The selected page redirects outside its origin to {destination}. "
                                         f"If this is the intended site, start a new run at {destination}/.")
                    return
                self.warnings.append("No usable sitemap. Select --link-crawl to follow bounded internal links.")
