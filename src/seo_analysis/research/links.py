"""Directional link observations. Absence from a sample never proves loss."""
from collections import Counter, defaultdict
import idna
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


def normalize(rows, accounting=None):
    skipped = 0
    links = []
    for row in rows:
        if accounting is not None:
            accounting["raw"] += 1
        try:
            src, ref = endpoint(row.get("source_url"))
            dst, dest = endpoint(row.get("url"))
        except (ValueError,TypeError):
            skipped += 1
            continue
        if ref == dest:
            if accounting is not None:
                accounting["internal"] += 1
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
    if accounting is not None:
        accounting["invalid"] = skipped
    return links, skipped


BEST_RULES = (("status","Active",{"active"}), ("follow","Follow",{"yes"}),
              ("kind","Text",{"text"}), ("placement","In content",{"content"}),
              ("mobile","Mobile friendly",{"yes","true","1"}))


def best(link):
    return all(link[key] in values for key,_,values in BEST_RULES)


def explain_best(rows, statuses, selected):
    chosen = {pair(item) for item in selected}
    missing, failed = Counter(), Counter()
    reasons = []
    for r in rows:
        why = []
        for key,label,values in BEST_RULES:
            if r[key] not in values:
                unknown = r[key] in ("","unknown")
                (missing if unknown else failed)[label] += 1
                why.append(label+(" unknown" if unknown else " failed"))
        if statuses[pair(r)]=="Conflict":
            failed["Consistent pair status"] += 1
            why.append("Conflicting status")
        if not why and pair(r) not in chosen:
            failed["One pair per domain"] += 1
            why.append("Another pair represents this domain")
        reasons.append((r,why))
    return dict(rows=reasons,kept=sum(not why for _,why in reasons),
                criteria=[(label,failed[label],missing[label]) for label in
                          [rule[1] for rule in BEST_RULES]+["Consistent pair status","One pair per domain"]])


BULK_COLUMNS = {"line":"Line","input":"Input","scope":"Scope","target":"Analyzed target","result":"Result",
                "pairs":"Backlinks","domains":"Domains","active":"Active","follow":"Follow","nofollow":"Non-follow",
                "text":"Text","image":"Image","form":"Form","frame":"Frame"}


def bulk_target(value, default):
    scope = default
    parts = value.split(maxsplit=1)
    if len(parts)==2 and parts[0].lower() in ("domain","url","prefix"):
        scope,value = parts[0].lower(),parts[1]
    if scope=="auto":
        scope = "url" if "://" in value else "domain"
    if len(value)>2048 or "#" in value:
        raise ValueError
    if scope=="domain" and "://" not in value:
        if "/" in value or "?" in value:
            raise ValueError
        value = "https://"+value
    url,domain_name = endpoint(value)
    hostname = urlsplit(url).hostname
    if "." not in hostname:
        raise ValueError
    idna.encode(hostname,uts46=True)
    return scope,domain_name,domain_name if scope=="domain" else url


def bulk_profile(rows, lines, default, sort):
    by_domain = defaultdict(list)
    for r in rows:
        by_domain[r["dest"]].append(r)
    statuses = pair_status(rows)
    results,seen = [],{}
    for number,value in lines:
        item = dict(line=number,input=value)
        results.append(item)
        try:
            scope,domain_name,target = bulk_target(value,default)
        except (ValueError,UnicodeError):
            item["result"]="Invalid domain or URL"
            continue
        item.update(scope=scope,target=target)
        if (scope,target) in seen:
            item["result"]=f"Duplicate of line {seen[scope,target]}"
            continue
        seen[scope,target]=number
        evidence = [r for r in by_domain.get(domain_name,()) if scope=="domain" or
                    (r["dst"].startswith(target) if scope=="prefix" else r["dst"]==target)]
        if not evidence:
            item["result"]="No evidence"
            continue
        pairs = {pair(r) for r in evidence}
        item.update(result="Observed",pairs=len(pairs),domains=len({r["ref"] for r in evidence}),
                    active=sum(statuses[p]=="Active" for p in pairs))
        for name,key,expected in [("follow","follow","yes"),("nofollow","follow","no"),
                                  *((t,"kind",t) for t in ("text","image","form","frame"))]:
            item[name]=len({pair(r) for r in evidence if r[key]==expected})
    if sort!="line":
        results.sort(key=lambda r:(r.get(sort) is None,-r.get(sort,0),r["line"]))
    return results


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


INACTIVE = {"lost", "removed", "inactive"}
ATTRIBUTES = {"follow": "Follow", "link_type": "Link type", "placement": "Placement", "mobile": "Mobile friendly"}
CHANGES = ("First in sample", "Still active", "Reported lost", "Reactivated", "Historical", "Uncertain")


def pair(row):
    return row["src"], row["dst"]


def pair_status(rows):
    statuses = defaultdict(set)
    for r in rows:
        statuses[pair(r)].add(r["status"])
    return {key: "Active" if values == {"active"} else "Inactive" if values <= INACTIVE
            else "Unknown" if len(values)==1 else "Conflict" for key,values in statuses.items()}


def transition(old, now):
    if now=="Active":
        return {None:"First in sample","Active":"Still active","Inactive":"Reactivated"}.get(old,"Uncertain")
    if now=="Inactive":
        return "Reported lost" if old=="Active" else "Historical"
    return "Uncertain"


def inbound_ledger(before, after, target, earlier_counts, current_counts):
    """Account for each source row and match inbound URL pairs across two samples."""
    def sample(rows,counts):
        refs = defaultdict(dict)
        records = defaultdict(list)
        inbound = [r for r in rows if r["dest"]==target]
        statuses = pair_status(inbound)
        for r in inbound:
            key = pair(r)
            refs[r["ref"]][key] = statuses[key]
            records[key].append(str(r["row"]))
        counts.update({"outside":counts["raw"]-counts["invalid"]-counts["internal"]-len(inbound),
                       "repeated":len(inbound)-len(statuses),"pairs":len(statuses),"domains":len(refs),
                       "active":sum(v=="Active" for v in statuses.values()),
                       "active_domains":sum("Active" in group.values() for group in refs.values())})
        return refs,records

    def standing(group):
        if not group:
            return "Absent"
        values = set(group.values())
        if "Active" in values:
            return "Active"
        return "Inactive" if values=={"Inactive"} else "Uncertain"

    old,prior = sample(before,earlier_counts)
    new,current = sample(after,current_counts)
    rows = []
    summary = []
    for ref in sorted(old.keys() | new.keys()):
        a,b = old[ref],new[ref]
        first,last = standing(a),standing(b)
        missing = len(a.keys()-b.keys())
        change = transition(None if not a else first,last) if b else "Absent from sample"
        if change=="Reported lost" and any(b.get(k)!="Inactive" for k,v in a.items() if v!="Inactive"):
            change = "Uncertain"
        summary.append(dict(domain=ref,first=first,last=last,change=change,missing=missing,
                            before=len(a),after=len(b)))
        for key in sorted(a.keys() | b.keys()):
            status = transition(a.get(key),b[key]) if key in b else "Absent from sample"
            rows.append((ref,change,*key,a.get(key,"Absent"),b.get(key,"Absent"),status,
                         " | ".join(prior.get(key,()))," | ".join(current.get(key,()))))
    return dict(before=earlier_counts,after=current_counts,domains=summary,rows=rows,
                transitions=Counter(r[6] for r in rows),domain_changes=Counter(r["change"] for r in summary))


def review_flags(row, status):
    flags = []
    if status in ("Conflict","Unknown"):
        flags.append("Check status")
    if set(row["rel"].lower().replace(","," ").split()) & {"sponsored","ugc"}:
        flags.append("Sponsored or user content")
    if not row["anchor"].strip():
        flags.append("Missing anchor")
    if row["placement"] in ("footer","sidebar"):
        flags.append("Template placement")
    return flags


def network_accounting(rows, eligible, graph):
    """Classify directed domain connections before display caps, after target scoping."""
    incoming = defaultdict(set)
    for r in eligible:
        incoming[r["dest"]].add(r["ref"])
    pending = [graph["center"]]
    distance = {pending[0]:0}
    for dest in pending:
        for ref in incoming[dest]:
            if ref not in distance:
                distance[ref] = distance[dest]+1
                pending.append(ref)

    reasons = {}
    for r in rows:
        ref,dest = edge = (r["ref"],r["dest"])
        if edge in reasons:
            continue
        if edge in graph["displayed"]:
            reason = "Displayed"
        elif ref not in incoming.get(dest,()):
            reason = "Filtered out"
        elif dest not in distance:
            reason = "Outside incoming network"
        elif distance[dest]>=graph["depth"]:
            reason = "Beyond depth"
        else:
            reason = "Domain limit"
        reasons[edge] = reason
    return reasons, Counter(reasons.values()), distance


def network_slice(rows, target, center, node, depth, limit):
    """Only follow observed inbound edges, even when recentering beyond the initial tiers."""
    inbound = defaultdict(lambda: defaultdict(set))
    for r in rows:
        inbound[r["dest"]][r["ref"]].add(pair(r))
    root = target
    if center and center!=target:
        seen, pending = {target}, [target]
        while pending and center not in seen:
            for ref in inbound.get(pending.pop(), {}):
                if ref not in seen:
                    seen.add(ref)
                    pending.append(ref)
        if center in seen:
            root = center
    selected, nodes, truncated = upstream(rows, root, limit, depth)
    active = node if node in nodes else root
    refs = sorted(((ref,len(pairs)) for ref,pairs in inbound.get(active,{}).items()),
                  key=lambda x:(-x[1],x[0]))
    displayed = {(r["ref"],r["dest"]) for r in selected}
    return selected,dict(nodes=nodes, truncated=truncated, center=root, active=active,
                         missing_focus=bool((center and center!=root) or (node and node!=active)),
                         incoming=refs, displayed=displayed, depth=depth,limit=limit)


def upstream(rows, target, limit=18, depth=3):
    """Keep a deterministic bounded incoming neighborhood and all evidence for its edges."""
    incoming = defaultdict(lambda: defaultdict(set))
    for r in rows:
        incoming[r["dest"]][r["ref"]].add(pair(r))
    levels = {target:0}
    frontier = [target]
    connections = set()
    truncated = False
    for level in range(1,depth+1):
        next_level = []
        for dest in frontier:
            for ref, pairs in sorted(incoming[dest].items(),key=lambda item:(-len(item[1]),item[0])):
                if ref not in levels:
                    if len(levels)>=limit:
                        truncated = True
                        continue
                    levels[ref] = level
                    next_level.append(ref)
                connections.add((ref,dest))
        frontier = next_level
    nodes = {}
    height = max(sum(v==level for v in levels.values()) for level in range(depth+1))
    for level in range(depth+1):
        names = [name for name,v in levels.items() if v==level]
        for i,name in enumerate(names):
            nodes[name] = (110+(depth-level)*245, 34+54*i+27*(height-len(names)))
    return ([r for r in rows if (r["ref"],r["dest"]) in connections],nodes,truncated)
