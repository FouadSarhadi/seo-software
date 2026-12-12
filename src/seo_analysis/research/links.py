"""Directional link observations. Absence from a sample never proves loss."""
from collections import defaultdict
from functools import lru_cache
from ipaddress import ip_address
import json
from urllib.parse import urlsplit

from publicsuffixlist import PublicSuffixList

from seo_analysis.core.urls import url_key

PSL = PublicSuffixList()


@lru_cache(maxsize=16384)
def domain(host):
    try:
        return str(ip_address(host))
    except ValueError:
        return PSL.privatesuffix(host) or host


def endpoint(value):
    if not value or any(c.isspace() or ord(c)<32 for c in value) or "\\" in value:
        raise ValueError("Invalid link")
    parts = urlsplit(value)
    if parts.scheme not in ("http","https") or not parts.hostname or parts.username is not None or parts.port == 0:
        raise ValueError("Invalid link")
    canonical = url_key(value)
    return canonical, domain(urlsplit(canonical).hostname)


def site(value):
    raw = value.strip()
    return endpoint(raw if "://" in raw else "https://" + raw)[1]


def crawl_rows(path):
    with path.open(encoding="utf8") as file:
        for i,line in enumerate(file,1):
            if not line.strip():
                continue
            page = json.loads(line)
            markup = page.get("markup") or {}
            details = markup.get("link_details")
            if details is None:
                details = [{"url":u} for u in markup.get("links",[])]
            for j,item in enumerate(details,1):
                yield dict(item,source_url=page.get("final_url") or page.get("url"),
                           row=f"{i}.{j}",link_status="active")


def normalize(rows):
    skipped = 0
    links = []
    for row in rows:
        try:
            src, ref = endpoint(row.get("source_url"))
            dst, dest = endpoint(row.get("url"))
        except (ValueError,TypeError):
            skipped += 1
            continue
        if ref == dest:
            continue
        rel = row.get("rel","").casefold()
        follow = row.get("follow","").casefold()
        flags = set(rel.replace(","," ").split())
        if flags & {"nofollow","sponsored","ugc"} or follow in ("no","false","0","nofollow"):
            follow = "no"
        elif "follow" in flags or follow in ("yes","true","1","follow","dofollow"):
            follow = "yes"
        else:
            follow = "unknown"
        item = dict(src=src,dst=dst,ref=ref,dest=dest,anchor=row.get("anchor",""),rel=rel,
                    follow=follow,kind=row.get("link_type","").casefold(),row=row["row"],
                    placement=row.get("placement","").casefold(),mobile=row.get("mobile","").casefold(),
                    status=row.get("link_status","").casefold() or "unknown")
        links.append(item)
    return links, skipped


def best(link):
    return (link["status"]=="active" and link["follow"]=="yes" and link["kind"]=="text"
            and link["placement"]=="content" and link["mobile"] in ("yes","true","1"))


def edges(rows, preset="all"):
    grouped = defaultdict(list)
    for r in rows:
        if preset=="best" and not best(r):
            continue
        grouped[r["src"],r["dst"]].append(r)
    result, seen = [], set()
    for pair, evidence in sorted(grouped.items()):
        r = evidence[0]
        if preset=="best" and r["ref"] in seen:
            continue
        seen.add(r["ref"])
        result.append(dict(r,evidence=evidence))
    return result


def compare(rows, sites):
    sources = {s:set() for s in sites}
    for r in rows:
        if r["dest"] in sources and r["status"] not in ("lost","removed","inactive"):
            sources[r["dest"]].add(r["ref"])
    matrix = []
    for ref in sorted(set().union(*sources.values())):
        cells = [ref in sources[s] for s in sites]
        if not cells[0]:
            label = "Prospect"
        elif not any(cells[1:]):
            label = "Unique"
        else:
            label = "Shared"
        matrix.append((ref,cells,label))
    return sources, matrix
