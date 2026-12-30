"""Bounded discovery from canonical tags, public navigation and GSC candidates."""

from collections import deque
from urllib.parse import urlsplit, urldefrag, unquote
from seo_analysis.core.urls import url_key
from seo_analysis.web.sitemap import SitemapEntry


def candidate(url, fetcher):
    try:
        parts = urlsplit(url)
        path = unquote(parts.path).lower()
        return (
            not parts.query
            and parts.username is None
            and fetcher.in_scope(url)
            and not any(
                w in path
                for w in (
                    "logout",
                    "signout",
                    "log-out",
                    "delete",
                    "wp-admin",
                    "wp-login",
                    "checkout",
                    "add-to-cart",
                )
            )
            and not path.endswith(
                (
                    ".zip",
                    ".pdf",
                    ".mp4",
                    ".png",
                    ".jpg",
                    ".jpeg",
                    ".svg",
                    ".gif",
                    ".webp",
                    ".xml",
                    ".css",
                    ".js",
                )
            )
        )
    except ValueError:
        return False


class Expansion:
    def __init__(self):
        self.listed = set()
        self.pending = {}
        self.deferred = deque()
        self.methods = {}
        self.truncated = False

    def prepare(self, discovery):
        cfg = discovery.cfg
        reserve = cfg.limit // 5
        while len(discovery.queue) > cfg.limit - reserve:
            item = discovery.queue.pop()
            self.deferred.appendleft(item)
            key = url_key(item[0].url)
            discovery.seen.discard(key)
            parts = urlsplit(key)
            if parts.query:
                discovery.variants[parts.path] -= 1
        discovery.follow_links = True
        if cfg.max_depth:
            for url in cfg.seeds:
                self.offer(discovery, url, "GSC candidate", "GSC", 1)

    def offer(self, discovery, url, method, ref, depth):
        if depth > discovery.cfg.max_depth or not candidate(url, discovery.fetcher):
            return
        clean = urldefrag(url).url
        key = url_key(clean)
        if key in discovery.seen or key in self.listed:
            return
        if len(self.pending) >= max(10000, discovery.cfg.limit) and key not in self.pending:
            self.truncated = True
            return
        order = {"Canonical": 0, "GSC candidate": 1, "Internal link": 2}
        if key not in self.pending or order[method] < order[self.pending[key][0]]:
            self.pending[key] = (method, clean, ref, depth)

    def refill(self, discovery):
        if discovery.queue:
            return
        for key, (method, url, ref, depth) in sorted(
            self.pending.items(),
            key=lambda entry: {"Canonical": 0, "GSC candidate": 1, "Internal link": 2}[
                entry[1][0]
            ],
        ):
            if len(discovery.seen) >= discovery.cfg.limit:
                break
            discovery.add(SitemapEntry(url, "", ref), depth)
            self.methods[key] = method
            del self.pending[key]
        while self.deferred and len(discovery.seen) < discovery.cfg.limit:
            discovery.add(*self.deferred.popleft())
        if self.pending or self.deferred:
            discovery.skipped["page_limit"] = max(
                discovery.skipped["page_limit"], len(self.pending) + len(self.deferred)
            )
