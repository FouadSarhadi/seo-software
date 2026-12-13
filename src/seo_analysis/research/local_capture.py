"""Read inert, analyst-supplied Google pages. No network or browser session."""
from datetime import datetime
import json
from hashlib import sha256
from urllib.parse import parse_qs, urljoin, urlsplit

from bs4 import BeautifulSoup
from seo_analysis.research.discovery import key
from seo_analysis.research.observation_bundle import Capture, ObservationBundle, Result, payload_digest
from seo_analysis.storage.keyword_store import market, text


def extract(raw):
    soup = BeautifulSoup(raw.decode("utf-8-sig"), "html.parser")
    for tag in soup.select("script,style,noscript,template"):
        tag.decompose()
    search = soup.select_one('textarea[name=q],input[name=q]')
    query = search.get("value", search.get_text()).strip() if search else ""
    if not query or soup.select_one('#captcha-form,form[action*="/sorry/"]'):
        raise ValueError("No readable search query or blocked page. Use a saved results page or manual entry.")
    urls, related = [], []
    for h in soup.select("#search h3, #rso h3"):
        a = h.find_parent("a", href=True)
        if not a or h.find_parent(id=["tads", "bottomads"]):
            continue
        url = a["href"]
        if url.startswith("/url?"):
            params = parse_qs(urlsplit(url).query)
            url = (params.get("q") or params.get("url") or [""])[0]
        if url.startswith(("https://", "http://")):
            urls.append(url)
    for a in soup.select('#bres a[href], #botstuff [data-snhf] a[href]'):
        parts = urlsplit(urljoin("https://www.google.com", a["href"]))
        if parts.hostname in ("www.google.com", "google.com") and parts.path == "/search":
            child = parse_qs(parts.query).get("q", [""])[0].strip()
            if child:
                related.append(child)
    if len(query)>256 or any(len(u)>4096 for u in urls) or any(len(r)>256 for r in related):
        raise ValueError("Candidates exceed review limits.")
    return dict(query=query, urls=urls[:100], related=related[:100],
                digest=sha256(raw).hexdigest(), truncated=max(len(urls),len(related))>100)


def reviewed(fields, pages, now):
    when = datetime.fromisoformat(fields.get("observed",""))
    if when.utcoffset() is None or when > now:
        raise ValueError("Use a past observation with a UTC offset.")
    if (now-when).total_seconds()>86400 and not fields.get("historical"):
        raise ValueError("Over 24 hours old. Confirm historical replay or provide a fresh sample.")
    requested = market(fields.get("market",""))
    if requested != market(fields.get("effective","")):
        raise ValueError("Market fallback. Keep this sample separate from requested-market results.")
    source = dict(engine="Google", market=requested, language=text(fields.get("language",""),"language",32),
                  device=fields.get("device",""), observed=when.date().isoformat(),
                  location=text(fields.get("location",""),"location"), captured=when.isoformat())
    if source["device"] not in ("desktop","mobile") or fields.get("confirm")!="yes":
        raise ValueError("Confirm the actual language, location, device, ranks and related blocks.")
    target = text(fields.get("target",""),"target")
    depth = int(fields.get("depth","0"))
    if not 1<=depth<=100:
        raise ValueError("Depth must be 1 to 100.")
    rows, captures, notes, seen = [], [], [], set()
    for i, page in enumerate(pages):
        def field(name):
            return fields.get(f"{name}{i}", "").strip()

        query = text(field("query"),"query",256)
        if not key(query) or key(query) in seen:
            raise ValueError("Use a single page per distinct query in this batch.")
        seen.add(key(query))
        urls = field("urls").splitlines()
        phrases = field("related").splitlines()
        state = field("state")
        if state not in ("observed","missing","empty","failed","unsupported") or bool(phrases)!=(state=="observed"):
            raise ValueError("Choose Observed for a populated related block. Otherwise leave its text blank.")
        if len(urls)>depth or len(phrases)>100:
            raise ValueError("Check depth and limit related searches to 100 per query.")
        for phrase in phrases or [""]:
            if phrases and not key(text(phrase,"related phrase",256)):
                raise ValueError("Invalid related phrase.")
            rows.append(dict(parent=query,child=phrase,surface="related",state=state,row=len(rows)+2))
        status = "complete" if len(urls)==depth else "partial" if urls else "failed"
        results = [Result(id=f"r{n}",kind="organic",rank=n,url=url)
                   for n,url in enumerate(urls,1)]
        captures.append(Capture(id=f"q{i+1}",query=query,engine="Google",language=source["language"],
            device=source["device"],requested_market=requested,effective_market=requested,
            observed_at=when,status=status,depth=len(urls),results=results,
            reason=None if status=="complete" else "Requested organic depth not observed"))
        notes.append(dict(query=query, original=page, status=status, state=state,
                          corrected=[k for k,v in (("query",query),("urls",urls),("related",phrases))
                                     if v!=page[k]]))
    digest = payload_digest(captures)
    identity = sha256(json.dumps([source,target,depth,digest,rows,notes],sort_keys=True).encode()).hexdigest()
    bundle = ObservationBundle(schema_version=1,kind="serp",collector="Reviewed local Google",
        collector_version="1",source_run_id=identity,target=target,captures_sha256=digest,captures=captures)
    return bundle, dict(source=source,rows=rows,review=notes,requested_depth=depth)
