"""Deterministic local editorial signals over one dated organic sample."""
from itertools import combinations
import re

from seo_analysis.analysis.fa_text import tokenize
from seo_analysis.core.urls import url_key
from seo_analysis.research.content_plan import cluster_queries


def clusters(captures):
    urls = {q:{url_key(r.url) for r in c.results if r.kind=="organic"} for q,c in captures.items()}
    overlaps = []
    for a,b in combinations(sorted(urls),2):
        shared = urls[a] & urls[b]
        if len(shared) >= 2:
            overlaps.append(dict(context="snapshot",queries=[a,b],shared_urls=sorted(shared),
                                 jaccard=len(shared)/len(urls[a] | urls[b])))
    groups = cluster_queries(overlaps)
    assigned = {q for g in groups for q in g["queries"]}
    groups.extend(dict(queries=[q],overlaps=[]) for q in sorted(urls.keys()-assigned))
    return groups


def includes(words, term):
    tokens = tokenize(term)
    n = len(tokens)
    return bool(n and any(words[i:i+n]==tokens for i in range(len(words)-n+1)))


def checks(title, body, terms):
    words = tokenize(body)
    covered = [q for q in terms if includes(words,q)]
    sentences = [len(tokenize(s)) for s in re.split(r"[.!?؟\n]+",body)]
    long = sum(n>30 for n in sentences)
    ideas = []
    if not title.strip():
        ideas.append("Add a descriptive title.")
    elif terms and not includes(tokenize(title),terms[0]):
        ideas.append("Check whether the title expresses the primary phrase: "+terms[0])
    if not words:
        ideas.append("Write the main content.")
    if long:
        ideas.append(f"Review {long} sentences longer than 30 tokens for clarity.")
    missing = [q for q in terms if q not in covered]
    if missing:
        ideas.append("Check whether these topics need an answer: " + " / ".join(missing))
    return dict(words=len(words),covered=covered,long=long,ideas=ideas,passages=passages(body))


def reference_profile(page):
    body = page.get("text") or ""
    sizes = [len(tokenize(s)) for s in re.split(r"[.!?\u061f\n]+",body)]
    sizes = [n for n in sizes if n]
    return dict(words=sum(sizes) or None, sentences=len(sizes) or None,
                average=round(sum(sizes)/len(sizes),1) if sizes else None,
                long=sum(n>30 for n in sizes) if sizes else None,
                title=page.get("title",""),meta=page.get("meta",""),h1=page.get("h1",""),
                outline=page.get("outline"),total=page.get("heading_total"),
                evidence=page.get("evidence_id"))


def reference_profiles(refs, pages, target):
    """Count each crawled URL once, even when it ranks for several phrases."""
    from statistics import median
    profiles = {}
    for ref in refs:
        key = url_key(ref["url"])
        if key in pages and key not in profiles:
            profiles[key] = dict(url=ref["url"],**reference_profile(pages[key]))
    measured = [p for p in profiles.values() if p["words"]]
    return dict(pages=list(profiles.values()),measured=len(measured),
                median_words=median(p["words"] for p in measured) if measured else None,
                median_length=median(p["average"] for p in measured) if measured else None,
                target=dict(url=target,**reference_profile(pages[url_key(target)])) if url_key(target) in pages else None)


def references(captures, terms, pages, target):
    records = []
    for q in terms:
        if q not in captures:
            continue
        c = captures[q]
        for r in sorted(c.results,key=lambda x:x.rank):
            if r.kind!="organic" or url_key(r.url)==url_key(target):
                continue
            p = pages.get(url_key(r.url),{})
            words = tokenize(p.get("text") or "")
            records.append(dict(term=q,capture=c.id,rank=r.rank,url=r.url,title=r.title,
                                date=c.observed_at.isoformat(),evidence=p.get("evidence_id"),
                                excerpt=(p.get("text") or "")[:320],words=len(words) if words else None,
                                present=includes(words,q) if words else None))
    return records


def compare_checks(before, after):
    return {k:after[k]-before[k] for k in ("words","long")} | {
        "gained": sorted(set(after["covered"])-set(before["covered"])),
        "lost": sorted(set(before["covered"])-set(after["covered"]))}


def passages(body):
    return [m.group().strip() for m in re.finditer(r"[^.!?؟\n]+",body)
            if len(tokenize(m.group()))>30][:25]


def reference_terms(refs,terms):
    from collections import defaultdict
    seen = defaultdict(dict)
    ignore = set(tokenize(" ".join(terms)))
    for ref in refs:
        for word in tokenize(ref["excerpt"]):
            if len(word)>=4 and word not in ignore:
                seen[word].setdefault(url_key(ref["url"]),ref)
    return [(word,list(pages.values())) for word,pages in
            sorted(seen.items(),key=lambda item:(-len(item[1]),item[0])) if len(pages)>1][:12]


def formatted(body):
    from html import escape
    blocks = []
    for line in body.splitlines():
        tag = "h2" if line.startswith("## ") else "p"
        if tag=="h2":
            line=line[3:]
        if line.startswith("- "):
            line="• "+line[2:]
        text = re.sub(r"\*\*([^*]+)\*\*",r"<strong>\1</strong>",escape(line))
        blocks.append(f'<{tag} dir="auto">{text}</{tag}>')
    return "".join(blocks)
