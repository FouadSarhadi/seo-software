"""Internal link evidence from stored crawl records only."""
from collections import defaultdict
from urllib.parse import urlsplit

from seo_analysis.core.urls import url_key
from seo_analysis.research.audit_duplicates import usable


def observed_index(pages):
    index = defaultdict(list)
    for page in pages:
        index[url_key(page.url)].append(page)
    return index


def destinations(page):
    host = urlsplit(url_key(page.url)).netloc
    details = {}
    for item in page.link_details:
        details.setdefault(item.get("url"),item)
    seen = set()
    for href in page.links:
        try:
            raw = urlsplit(href)
            if raw.username is not None or raw.scheme not in ("http","https") or raw.port==0:
                continue
            key = url_key(href)
            if key in seen or urlsplit(key).netloc!=host:
                continue
        except ValueError:
            continue
        seen.add(key)
        yield key,details.get(href,{})


def classify(matches):
    if not matches:
        return "Unobserved",None
    if len(matches)>1:
        return "Ambiguous",None
    page = matches[0]
    if page.status and 400<=page.status<600:
        return "HTTP error",page
    if page.redirect_count or page.redirect_to or page.fetch_state.startswith("redirect_"):
        return "Redirect",page
    if page.status and 200<=page.status<300 and page.fetch_state in ("ok","non_html"):
        return "Direct",page
    return "Inconclusive",page


def links(pages):
    index = observed_index(pages)
    for source in pages:
        if not usable(source):
            continue
        for key,detail in destinations(source):
            status,page = classify(index.get(key))
            yield dict(source=source,url=key,page=page,status=status,detail=detail)


def recheck(before, after):
    index = observed_index(before)
    if not any(classify(matches)[0]=="HTTP error" for matches in index.values()):
        return
    later = observed_index(after)
    for source in before:
        if not usable(source):
            continue
        current = later.get(url_key(source.url),[])
        page = current[0] if len(current)==1 and usable(current[0]) else None
        observed = None
        for key,_ in destinations(source):
            status,target = classify(index.get(key))
            if status!="HTTP error":
                continue
            if observed is None:
                observed = {k for k,_ in destinations(page)} if page else set()
            verdict = "Unassessed"
            if key in observed:
                result,_ = classify(later.get(key))
                verdict = {"HTTP error":"Still failing","Redirect":"Redirect","Direct":"Responding"}.get(result,verdict)
            elif page and page.links_complete:
                verdict = "Link removed"
            yield dict(source=source.url,url=key,prior=target.status,verdict=verdict)
