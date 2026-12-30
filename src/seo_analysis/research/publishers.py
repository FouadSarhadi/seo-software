"""Explicit public topic requests. Keep readership and publication evidence separate."""
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone, timedelta
from html import unescape
from urllib.parse import quote
import requests

from seo_analysis.research.keyword_suggestions import _get
from seo_analysis.research.topic_relevance import news

COMMUNITIES = ("webmasters", "stackoverflow", "cooking", "travel", "bicycles", "workplace")
SOURCES = ("Google News", "Open Library", "Stack Exchange", "Crossref", "Wikimedia readership")


def retrieve(name, term, lang, community, now):
    if name == "Google News":
        stories = news(term, lang)
        if stories is None:
            raise ValueError
        return [[x["publisher"], x["title"], x["date"] + " · " + x["edition"]] for x in stories]
    if name == "Open Library":
        data = _get("https://openlibrary.org/search.json", dict(
            q=term, limit=12, fields="title,author_name,first_publish_year"))
        return [[", ".join(x.get("author_name", [])[:3]), x["title"], str(x.get("first_publish_year", ""))]
                for x in data["docs"]]
    if name == "Stack Exchange":
        data = _get("https://api.stackexchange.com/2.3/search/advanced", dict(
            site=community, title=term, sort="relevance", pagesize=15))
        return [[community, unescape(x["title"]), str(x["answer_count"]) + " answers"] for x in data["items"]]
    if name == "Crossref":
        data = _get("https://api.crossref.org/works", {"query.title": term, "rows": 15,
                                                       "select": "title,publisher,DOI"})
        return [[x.get("publisher", ""), x["title"][0], x.get("DOI", "")]
                for x in data["message"]["items"] if x.get("title")]
    language = lang or ("fa" if any("\u0600" <= c <= "\u06ff" for c in term) else "en")
    hits = _get(f"https://{language}.wikipedia.org/w/api.php",
                dict(action="query", list="search", srsearch=term, srlimit=1, format="json"))["query"]["search"]
    if not hits:
        return []
    title = hits[0]["title"]
    article = quote(title.replace(" ", "_"), safe="")
    until = now.date().replace(day=1) - timedelta(days=1)
    start = until.replace(day=1)
    for _ in range(11):
        start = (start-timedelta(days=1)).replace(day=1)
    url = ("https://wikimedia.org/api/rest_v1/metrics/pageviews/per-article/"
           f"{language}.wikipedia/all-access/user/{article}/monthly/{start:%Y%m%d}/{until:%Y%m%d}")
    return [[language + ".wikipedia", title, x["timestamp"][:6] + " · " + str(x["views"]) + " views"]
            for x in _get(url, {})["items"]]


def collect(term, lang, community, selected):
    if (not 1 <= len(term) <= 150 or community not in COMMUNITIES or
            (lang and not (lang.isascii() and lang.isalpha() and 2 <= len(lang) <= 3))):
        raise ValueError
    names = [name for name in SOURCES if name in selected]
    if not names:
        raise ValueError
    now = datetime.now(timezone.utc)

    def read(name):
        try:
            rows = retrieve(name, term, lang, community, now)
            unique = list(dict.fromkeys(tuple(str(cell)[:500] for cell in row) for row in rows))
            return dict(source=name, rows=[list(row) for row in unique], state="Observed" if unique else "No results")
        except (ValueError, AttributeError, IndexError, KeyError, TypeError, requests.RequestException):
            return dict(source=name, rows=[], state="Unavailable")

    with ThreadPoolExecutor(max_workers=4) as pool:
        results = list(pool.map(read, names))
    counts = Counter(row[0] for item in results if item["source"] in ("Google News", "Crossref")
                     for row in item["rows"] if row[0])
    return dict(publisher_topic=term, domain="", language=lang, community=community, results=results,
                observed=now.isoformat(), publishers=[list(pair) for pair in counts.most_common(12)])
