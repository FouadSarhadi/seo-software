"""Local page assignments and deterministic evidence priorities."""
from collections import defaultdict
from urllib.parse import urlsplit

from seo_analysis.analysis.fa_text import tokenize
from seo_analysis.core.network import HttpOrigin
from seo_analysis.core.urls import url_key

TOOL = "studio.page-campaign"
FILE = "assignments.json"
PRIORITIES = ("High","Audit","Review","Phrase","No ideas","Unassessed","Needs URL")


def host(value):
    if not value or any(c.isspace() or c in "/?#:@ " for c in value):
        raise ValueError("Enter a hostname without a path or port.")
    return HttpOrigin.from_url("https://"+value).host


def in_scope(url, domain):
    name = urlsplit(url).hostname
    return name==domain or name.endswith("."+domain)


def assignments(name, domain, lines, pages):
    domain = host(domain)
    name = name.strip()
    if not name or len(name)>100:
        raise ValueError("Name this campaign in 100 characters or fewer.")
    records = {}
    for i,line in enumerate(lines.splitlines(),1):
        if not line.strip():
            continue
        phrase,_,target = line.partition("|")
        phrase,target = phrase.strip(),target.strip()
        words = tuple(tokenize(phrase))
        if not words or len(phrase)>512 or len(target)>2048:
            raise ValueError(f"Check the phrase and URL length on line {i}.")
        if target:
            if any(c.isspace() or c in "#|"+chr(92) for c in target):
                raise ValueError(f"Check the address on line {i}.")
            HttpOrigin.from_url(target)
            target = url_key(target)
            if not in_scope(target,domain):
                raise ValueError(f"Line {i} is outside the chosen domain.")
        if words in records and records[words]["url"]!=target:
            raise ValueError(f"Conflicting assignments on line {i}. Choose one page per phrase.")
        records.setdefault(words,dict(phrase=phrase,url=target,reason="Assigned" if target else "No match"))
    if not 1<=len(records)<=200:
        raise ValueError("Use 1 to 200 distinct phrases.")
    pending = {k:[] for k,r in records.items() if not r["url"]}
    if pending:
        for url,page in pages.items():
            if not in_scope(url,domain):
                continue
            title = " "+" ".join(tokenize(page.get("title") or ""))+" "
            body = " "+" ".join(tokenize(page.get("text") or ""))+" "
            for words,options in pending.items():
                phrase = " "+" ".join(words)+" "
                score = 2*(phrase in title)+(phrase in body)
                if score:
                    options.append((score,url))
        for words,options in pending.items():
            if not options:
                continue
            priority = max(n for n,_ in options)
            winners = sorted(url for n,url in options if n==priority)
            if len(winners)>1:
                records[words].update(reason="Tied matches",candidates=winners[:5])
            else:
                records[words].update(url=winners[0],reason={1:"Body",2:"Title",3:"Title and body"}[priority])
    return dict(name=name,domain=domain,rows=list(records.values()))


def prioritize(rows, inspect):
    groups = defaultdict(list)
    for row in rows:
        groups[row["url"]].append(row)
    results = []
    for url,group in groups.items():
        terms = [r["phrase"] for r in group]
        check = inspect(url,terms) if url else None
        priority = "Unassessed" if url else "Needs URL"
        ideas = []
        if check:
            ideas = check["ideas"]
            priority = min((k for k,_ in ideas),key=PRIORITIES.index,default="No ideas")
        results.append(dict(url=url,rows=group,terms=terms,priority=priority,ideas=ideas,
                            evidence=check["page"].get("evidence_id") if check else None))
    return sorted(results,key=lambda r:(PRIORITIES.index(r["priority"]),-len(r["ideas"]),r["url"]))
