"""Compare a single revision with the text of one project crawl."""
from collections import Counter
import json

from seo_analysis.analysis.fa_text import word_spans
from seo_analysis.core.urls import url_key

WIDTH = 8


def windows(spans):
    for i in range(len(spans)-WIDTH+1):
        yield tuple(s[0] for s in spans[i:i+WIDTH]),i


def excerpt(text, spans, at):
    return text[spans[at][1]:spans[at+WIDTH-1][2]]


def review(body, target, path):
    body = body.replace("\r\n","\n").replace("\r","\n")
    draft = list(word_spans(body))
    positions = {}
    for key,i in windows(draft):
        positions.setdefault(key,i)
    skipped = Counter()
    seen,covered = set(),set()
    matches = []
    eligible = 0
    target_key = url_key(target)
    if positions:
        with path.open(encoding="utf8") as stream:
            for line in stream:
                if not line.strip():
                    continue
                page = json.loads(line)
                url = page["url"]
                key = url_key(url)
                final = url_key(page.get("final_url") or url)
                if target_key in (key,final):
                    skipped["Target or redirect to target"] += 1
                    continue
                if (page.get("extraction_state") in ("truncated","empty") or
                        page.get("final_status")!=200 or page.get("fetch_state")!="ok"
                        or key!=final or len(page.get("chain") or ())>1):
                    skipped["Incomplete or indirect response"] += 1
                    continue
                if key in seen:
                    skipped["Repeated URL"] += 1
                    continue
                text = page.get("text") or ""
                spans = list(word_spans(text))
                if len(spans)<WIDTH:
                    skipped["Too little extracted text"] += 1
                    continue
                seen.add(key)
                eligible += 1
                hits = {}
                for phrase,j in windows(spans):
                    if phrase in positions:
                        hits.setdefault(phrase,j)
                if not hits:
                    continue
                covered.update(hits)
                first = min(hits,key=positions.__getitem__)
                i = positions[first]
                matches.append(dict(url=url,evidence=page.get("evidence_id",""),count=len(hits),
                                    draft=excerpt(body,draft,i),source=excerpt(text,spans,hits[first]),
                                    start=draft[i][1],end=draft[i+WIDTH-1][2]))
    offsets = {}
    last = units = 0
    for pos in sorted({r[k] for r in matches for k in ("start","end")}):
        units += len(body[last:pos].encode("utf-16-le"))//2
        offsets[pos] = units
        last = pos
    for row in matches:
        row.update(start=offsets[row["start"]],end=offsets[row["end"]])
    return dict(width=WIDTH,total=len(positions),matched=len(covered),eligible=eligible,skipped=dict(skipped),
                rows=sorted(matches,key=lambda r:(-r["count"],r["url"])))
