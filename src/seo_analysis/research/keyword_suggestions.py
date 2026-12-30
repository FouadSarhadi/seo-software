"""One explicit search per chosen feed. Never infer search volume from autocomplete."""

from concurrent.futures import ThreadPoolExecutor
from functools import lru_cache
import json
import os
import time

import requests

from seo_analysis.research.keyword_signals import topic_words, suggestion_key, question
from seo_analysis.research.topic_sources import HEADERS, topics

DEFAULT = ("Bing", "DuckDuckGo", "Yahoo", "Qwant")
VERTICALS = {"YouTube suggestions": "yt", "Shopping suggestions": "sh", "Image suggestions": "i"}
OPTIONAL = (*VERTICALS, "Crossref", "Google autocomplete", "Wikidata", "Stack Exchange", "Yandex", "Datamuse", "Google via SerpApi", "Wikimedia")
SUGGEST = "studio.keyword-ideas"
OBSERVATION = "studio.google-preview"


def _get(url, params):
    with requests.get(
        url,
        params=params,
        headers=HEADERS,
        stream=True,
        allow_redirects=False,
        timeout=(3, 6),
    ) as response:
        if response.status_code != 200:
            raise ValueError("Provider unavailable")
        chunks = bytearray()
        for piece in response.iter_content(chunk_size=16384):
            chunks.extend(piece)
            if len(chunks) > 750000:
                raise ValueError("Response exceeds limit")
        return json.loads(chunks.decode("utf-8-sig"))


def public_request(name, seed, language, market):
    if name == "Crossref":
        return "https://api.crossref.org/works", {"query.title": seed, "rows": 12, "select": "title"}
    if name in VERTICALS or name == "Google autocomplete":
        params = {"client": "firefox", "q": seed, "hl": language, "ie": "utf-8", "oe": "utf-8"}
        if not language:
            params.pop("hl")
        if market:
            params["gl"] = market
        if name in VERTICALS:
            params["ds"] = VERTICALS[name]
        return "https://suggestqueries.google.com/complete/search", params
    if name == "Wikidata":
        return "https://www.wikidata.org/w/api.php", dict(
            action="wbsearchentities", search=seed, language=language, uselang=language,
            format="json", limit=10,
        )
    if name == "Stack Exchange":
        return "https://api.stackexchange.com/2.3/search/advanced", dict(
            site="webmasters", title=seed, sort="relevance", pagesize=20
        )
    if name == "Bing":
        return "https://api.bing.com/osjson.aspx", dict(
            query=seed, **({"market": f"{language}-{market}"} if market and language else {})
        )
    if name == "DuckDuckGo":
        return "https://duckduckgo.com/ac/", dict(q=seed, type="list")
    if name == "Yahoo":
        return "https://search.yahoo.com/sugg/gossip/gossip-us-ura/", dict(
            output="fxjson", command=seed
        )
    if name == "Qwant":
        locale = {"fr": "fr_FR", "de": "de_DE", "es": "es_ES"}.get(language, "en_US")
        return "https://api.qwant.com/v3/suggest", dict(q=seed, locale=locale)
    if name == "Yandex":
        return "https://suggest.yandex.com/suggest-ff.cgi", dict(
            part=seed, **({"lang": language} if language else {})
        )
    if name == "Datamuse":
        if language != "en":
            raise ValueError("English only")
        query = dict(s=seed, max=20)
        if os.environ.get("SHERLOCK_DATAMUSE_KEY"):
            query["key"] = os.environ["SHERLOCK_DATAMUSE_KEY"]
        return "https://api.datamuse.com/sug", query
    raise ValueError("Unsupported feed")


def _google(seed, language, market):
    key = os.environ.get("SHERLOCK_SERPAPI_KEY")
    if not key:
        raise ValueError("No key configured")
    # Neither a paid account nor extra credits qualify. Check again on every cache miss.
    account = _get("https://serpapi.com/account.json", dict(api_key=key))
    remaining = account.get("plan_searches_left")
    if (
        account.get("plan_id") != "free"
        or type(remaining) is not int
        or remaining < 1
        or account.get("total_searches_left") != remaining
    ):
        raise ValueError("Unverified free allowance")
    data = _get(
        "https://serpapi.com/search.json",
        dict(engine="google", q=seed, gl=market.lower(), hl=language, api_key=key),
    )
    if (
        data["search_metadata"]["status"] != "Success"
        or data["search_parameters"]["q"] != seed
    ):
        raise ValueError("No verified results")
    return [
        (r["question"], "Google questions") for r in data.get("related_questions", [])
    ] + [
        (r["query"], "Google related searches")
        for r in data.get("related_searches", [])
    ]


@lru_cache(maxsize=256)
def _fetch(name, seed, language, market, window):
    if name == "Google via SerpApi":
        return _google(seed, language, market)
    if name == "Wikimedia":
        items = topics(seed, language)
        if not items["items"] and items["unavailable"]:
            raise ValueError("No reference data")
        return [(r["term"], "Reference") for r in items["items"]]
    raw = _get(*public_request(name, seed, language, market))
    if name == "Crossref":
        return [(item["title"][0], "Reference") for item in raw["message"]["items"] if item.get("title")]
    if name == "Stack Exchange":
        from html import unescape
        return [(unescape(item["title"]), "Reference") for item in raw["items"]]
    if name == "Wikidata":
        return [(item["label"], "Reference") for item in raw["search"] if item.get("label")]
    if name == "Qwant":
        values = [item["value"] for item in raw["data"]["items"]]
    elif name == "Datamuse":
        values = [item["word"] for item in raw]
    else:
        if not isinstance(raw, list) or suggestion_key(raw[0]) != suggestion_key(seed):
            raise ValueError("Mismatched response")
        values = raw[1]
    if not isinstance(values, list) or not all(isinstance(v, str) for v in values):
        raise ValueError("No suggestion list")
    return [(v, "Autocomplete") for v in values]


def search(seed, language, market, providers, *, unscoped=False):
    seed = seed.strip()
    if (
        not 1 <= len(seed) <= 150
        or not suggestion_key(seed)
        or any(ord(c) < 32 for c in seed)
        or (not (unscoped and language == "") and (not language.isascii() or not language.isalpha() or not 2 <= len(language) <= 3))
        or (not (unscoped and market == "") and (
            not market.isascii() or not market.isalpha() or len(market) != 2
        ))
    ):
        raise ValueError("Choose a keyword, language and two-letter market.")
    names = list(dict.fromkeys(providers))
    if not names or any(n not in DEFAULT + OPTIONAL for n in names) or (not market and "Google via SerpApi" in names):
        raise ValueError("Select an available source.")

    def read(name):
        try:
            return _fetch(name, seed, language, market, int(time.monotonic() // 900))
        except (
            requests.RequestException,
            TypeError,
            ValueError,
            KeyError,
            IndexError,
            AttributeError,
            RecursionError,
        ):
            return None

    candidates: dict[str, dict] = {}
    counts = {}
    words = topic_words(seed)
    with ThreadPoolExecutor(max_workers=4) as pool:
        for name, values in zip(names, pool.map(read, names), strict=True):
            if values is None:
                counts[name] = None
                continue
            keys = set()
            for term, surface in values:
                if (
                    not isinstance(term, str)
                    or len(term) > 256
                    or any(ord(c) < 32 for c in term)
                ):
                    continue
                k = suggestion_key(term)
                if not k or k == suggestion_key(seed):
                    continue
                keys.add(k)
                tokens = topic_words(term)
                overlap = len(words & tokens) / len(words) if words else 0
                row = candidates.setdefault(
                    k,
                    dict(
                        term=term.strip(),
                        sources=[],
                        surfaces=[],
                        overlap=overlap,
                        checked=False,
                    ),
                )
                if name not in row["sources"]:
                    row["sources"].append(name)
                if surface not in row["surfaces"]:
                    row["surfaces"].append(surface)
                row["checked"] |= surface != "Reference" and (
                    overlap >= 0.85 or surface.startswith("Google")
                )
                row["is_question"] = (
                    question(term) or "Google questions" in row["surfaces"]
                )
            counts[name] = len(keys)
    items = sorted(
        candidates.values(),
        key=lambda r: (not r["checked"], -r["overlap"], -len(r["sources"]), r["term"]),
    )
    return dict(
        items=items,
        counts=counts,
        unavailable=[name for name, count in counts.items() if count is None],
    )
