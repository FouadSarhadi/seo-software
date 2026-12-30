"""Bounded topic discovery. Only the supplied seed and public suggestions leave the project."""
from collections import Counter
from datetime import datetime, timezone

from seo_analysis.research.keyword_signals import question, suggestion_key, topic_words
from seo_analysis.research.keyword_suggestions import VERTICALS, search

FEEDS = ("Google autocomplete", "Bing", "DuckDuckGo", *VERTICALS, "Yandex", "Crossref")
DEFAULT = FEEDS[:4]


def family(name):
    return "Google" if name in VERTICALS or name == "Google autocomplete" else name


def collect(seed, language, country, feeds, expand, owned=None, questions=False, *, offline=False, goal="auto", focus="", exclude=""):
    seed = seed.strip()
    wanted = topic_words(seed)
    if not wanted or (not feeds and not offline) or not set(feeds).issubset(FEEDS):
        raise ValueError("Choose a topic and at least one available feed.")
    from seo_analysis.research.topic_relevance import rank, terms
    prefer, avoid = terms(focus), terms(exclude)
    queue = [] if offline else [seed]
    prompt_language = language or ("fa" if any("\u0600" <= c <= "\u06ff" for c in seed) else "en")
    if questions and not offline and len(seed) <= 135:
        if prompt_language == "fa":
            queue.extend([seed + " چیست", "چگونه " + seed])
        elif prompt_language == "en":
            queue.extend(["what is " + seed, "how to use " + seed])
    seen = {suggestion_key(term) for term in queue}
    branches = set()
    cap = len(queue) + 3
    terms = {}
    attempts = []
    for phrase in queue:
        names = feeds if phrase == seed else [f for f in feeds if f != "Crossref"]
        if not names:
            break
        response = search(phrase, language, country, names, unscoped=True)
        attempts.append(dict(seed=phrase, counts=response["counts"]))
        def priority(item):
            return rank(item["term"], seed, goal, prefer, avoid, None, len({family(n) for n in item["sources"]}))
        for item in sorted(response["items"], key=lambda row: -priority(row)[0]):
            term = item["term"]
            key = suggestion_key(term)
            if key == suggestion_key(seed) or not wanted.issubset(topic_words(term)):
                continue
            row = terms.setdefault(key, dict(term=term, sources=[], parents=[], variants=[]))
            for field, values in (("sources", item["sources"]), ("parents", [phrase]), ("variants", [term])):
                row[field].extend(v for v in values if v not in row[field])
            modifiers = topic_words(term) - wanted
            if (expand and len(queue) < cap and len(term) <= 150 and key not in seen
                    and priority(item)[1] not in ("Access", "Organization", "Deprioritized")
                    and modifiers and not branches.intersection(modifiers)
                    and any(f != "Crossref" for f in item["sources"])):
                branches.update(modifiers)
                queue.append(term)
                seen.add(key)
    # Never expand from private observations. Do not merge the metrics of spelling variants.
    site = {}
    if owned:
        for record in owned["rows"]:
            term = record["query"]
            if wanted.issubset(topic_words(term)):
                site[term] = record
    rows = []
    for item in terms.values():
        term = item["term"]
        families = {family(s) for s in item["sources"] if s != "Crossref"}
        exact = site.get(term, {})
        rows.append(dict(**item, families=len(families), is_question=question(term),
                         clicks=exact.get("site_clicks"), impressions=exact.get("site_impressions")))
    rows.sort(key=lambda r: (-r["families"], -len(r["parents"]), -(r["impressions"] or 0), r["term"]))
    # Interleave topics without promoting single-family rows over corroborated ones.
    repeats = Counter()
    for row in rows:
        extra = sorted(topic_words(row["term"]) - wanted)
        group = (row["families"], extra[0] if extra else "")
        row["repeat"] = repeats[group]
        repeats[group] += 1
    rows.sort(key=lambda r: (-r["families"], r["repeat"]))
    keys = {r["term"] for r in rows}
    local = sorted((r for q, r in site.items() if q not in keys),
                   key=lambda r: -(r.get("site_impressions") or 0))
    return dict(seed=seed, language=language, country=country, attempts=attempts, rows=rows,
                observed=datetime.now(timezone.utc).isoformat(), owned=owned["source"] if owned else {},
                site_only=len(local), local=[{key: item.get(key) for key in ("query", "site_clicks", "site_impressions")}
                                            for item in local], questions=sum(bool(r["is_question"]) for r in rows),
                counts=dict(Counter(s for r in rows for s in r["sources"])),
                repeated=sum(r["families"] >= 2 for r in rows))


def export_rows(report):
    source = report["owned"]
    context = [report["seed"], report["observed"], report["language"], report["country"],
               source.get("period_start"), source.get("observed")]
    for row in report["rows"]:
        yield [row["term"], " | ".join(row["sources"]), row["families"], " | ".join(row["parents"]),
               " | ".join(row["variants"]), row["is_question"], row["clicks"], row["impressions"], *context, row.get("intent"), row.get("landing"), row.get("page_count")]
    for row in report["local"]:
        yield [row["query"], "Search Console", None, None, None, question(row["query"]),
               row["site_clicks"], row["site_impressions"], *context, None, None, None]
