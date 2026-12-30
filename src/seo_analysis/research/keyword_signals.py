"""Transparent wording and site-performance signals for Keyword Magic."""

from collections import Counter, defaultdict
from math import log1p
from urllib.parse import urlsplit

from seo_analysis.analysis.fa_text import tokenize
from seo_analysis.storage.keyword_store import keyword_key


# This is a comparison key for suggestions only. Do not use it to join metric rows.
def suggestion_key(value):
    return keyword_key(value).strip(" ؟?!.،,؛")


QUESTION_START = {
    "how",
    "what",
    "why",
    "when",
    "where",
    "who",
    "which",
    "whose",
    "whom",
    "is",
    "are",
    "am",
    "can",
    "could",
    "would",
    "should",
    "does",
    "do",
    "did",
    "will",
    "has",
    "have",
    "was",
    "were",
    "may",
    "آیا",
    "ایا",
    "چجوری",
    "چطوری",
}
QUESTION_WORDS = {
    "چگونه",
    "چرا",
    "چیست",
    "چطور",
    "کدام",
    "چند",
    "کجاست",
    "یعنی",
    "چیه",
    "کجا",
    "کیست",
    "چقدر",
    "چندم",
    "چنده",
    "how",
    "what",
    "why",
    "when",
    "where",
}
STOP = frozenset(
    """a an the for in to on or and of with is how what why which who can
    do does are by that it from vs about this my your as at be i
    با در به را از برای یک یا و می های ها است که آیا ایا چیست چگونه چرا چطور کدام
    کجا به چه بر هم خود من به این آن تا باید شود شده""".split()
)
RULES = (
    (
        "Navigational",
        set("login signin portal dashboard ورود لاگین پورتال پنل".split()),
        ("sign in", "log in", "ورود به", "سایت رسمی", "official website"),
    ),
    (
        "Transactional",
        set(
            "buy order download subscribe signup خرید سفارش دانلود ثبتنام رزرو".split()
        ),
        ("sign up", "book now", "ثبت نام", "درخواست دمو", "خرید آنلاین"),
    ),
    (
        "Commercial",
        set(
            "best review reviews comparison vs pricing price cost alternatives compare قیمت بهترین مقایسه هزینه تعرفه ارزان جایگزین تفاوت".split()
        ),
        ("top rated", "مزایا و معایب", "نقد و بررسی"),
    ),
    (
        "Informational",
        set(
            "guide tutorial meaning examples آموزش راهنما تعریف مزایا نمونه کاربرد مزایای".split()
        ),
        (),
    ),
)


def question(term):
    tokens = tokenize(term)
    return bool(
        "?" in term
        or "؟" in term
        or (
            tokens
            and (
                tokens[0] in QUESTION_START
                or QUESTION_WORDS.intersection(tokens)
                or "چه" in tokens
                and "است" in tokens
            )
        )
    )


def intent_hint(term):
    tokens = tokenize(term)
    padded = " " + " ".join(tokens) + " "
    for name, words, phrases in RULES:
        match = next((p for p in phrases if " " + p + " " in padded), None)
        if not match:
            match = next((w for w in tokens if w in words), None)
        if match:
            return name, match
    if question(term):
        return "Informational", "question wording"
    return "", ""


def describe(row):
    if row.get("intent"):
        return dict(label=row["intent"], source="Reported", clue="")
    label, clue = intent_hint(row["term"])
    return dict(label=label, source="Wording" if label else "", clue=clue)


def topic_words(term):
    """Conservative spelling folds for relevance only. Metrics always require exact text."""
    value = " ".join(tokenize(term))
    for spaced, joined in (
        ("نرم افزار", "نرمافزار"),
        ("سخت افزار", "سختافزار"),
        ("فرآیند", "فرایند"),
        ("وب سایت", "وبسایت"),
    ):
        value = value.replace(spaced, joined)
    words = set()
    for word in value.split():
        if word in STOP:
            continue
        for suffix in ("های", "ها"):
            if word.endswith(suffix) and len(word) > len(suffix) + 2:
                word = word[: -len(suffix)]
                break
        words.add(word)
    return words


def related_rows(term, rows):
    """Rank by inverse frequency of shared content words. Reject stopword-only matches."""
    seed = topic_words(term)
    if not seed:
        return []
    key = suggestion_key(term)
    counts: Counter[str] = Counter()
    candidates = []
    for item in rows:
        if suggestion_key(item["term"]) == key:
            continue
        words = topic_words(item["term"])
        if words & seed:
            counts.update(words & seed)
            candidates.append((item, words))
    weights = {word: 1 + log1p(len(candidates) / (counts[word] + 1)) for word in seed}
    total = sum(weights.values())
    ranked = []
    for item, words in candidates:
        common = words & seed
        coverage = sum(weights[w] for w in common) / total
        # Avoid e.g. 'olive oil' -> 'motor oil' when neither phrase contains the other.
        if len(seed) > 1 and len(common) == 1 and not words <= seed:
            continue
        ranked.append((coverage / (1 + 0.10 * len(words - seed)), item))
    ranked.sort(
        key=lambda pair: (-pair[0], -(pair[1].get("volume") or 0), pair[1]["term"])
    )
    return [r for _, r in ranked]


def suggestions(term, rows, observations=()):
    """All distinct observed PAA/related phrases followed by related catalog terms."""
    grouped = defaultdict(list)
    for row in rows:
        grouped[row["term"]].append(row)
    seen = {suggestion_key(term), ""}
    panels: dict[str, list] = {"questions": [], "related": []}

    def add(phrase, panel, source):
        key = suggestion_key(phrase)
        if key in seen:
            return
        seen.add(key)
        hits = grouped[phrase]
        match = hits[0] if len(hits) == 1 else {}
        panels[panel].append(
            dict(
                term=phrase,
                source=source,
                volume=match.get("volume"),
                row=match.get("row"),
            )
        )

    # A question returned on both Google surfaces belongs in Questions.
    for panel in panels:
        for record in observations:
            for phrase in record.get(panel, []):
                add(phrase, panel, record.get("label", "Google"))
    for row in related_rows(term, rows):
        is_question = question(row["term"]) or row.get("is_question")
        add(row["term"], "questions" if is_question else "related", "Catalog")
    return panels


def position_band(value):
    if not value or value < 1:
        return None
    return next((b for b in (1, 3, 5, 10, 20, 50) if value <= b), None)


def site_gaps(rows):
    """Compare displayed queries to other queries on the same site in the same rank band."""
    totals = defaultdict(Counter)
    for item in rows:
        band = position_band(item.get("site_position"))
        if (
            band
            and item.get("site_impressions")
            and item.get("site_clicks") is not None
        ):
            totals[band].update(
                dict(
                    clicks=item["site_clicks"],
                    impressions=item["site_impressions"],
                    n=1,
                )
            )
    out = {}
    for item in rows:
        band = position_band(item.get("site_position"))
        clicks = item.get("site_clicks")
        impressions = item.get("site_impressions") or 0
        if not band or impressions < 20 or clicks is None:
            continue
        other = totals[band]
        available = other["impressions"] - impressions
        if other["n"] < 6 or available < 100:
            continue
        rate = (other["clicks"] - clicks) / available
        out[item["row"]] = dict(
            gap=round(max(0, impressions * rate - clicks), 1),
            peers=other["n"] - 1,
            ctr=round(rate * 100, 2),
            upper=band,
        )
    return out


def analyze_serp(term, organic, links, website):
    """Observed competition signals only. Do not label these vendor difficulty or ranks."""

    def host(url):
        return (urlsplit(url).hostname or "").lower().removeprefix("www.")

    owner = host(website)

    def owned(domain):
        return bool(owner and (domain == owner or domain.endswith("." + owner)))

    tokens = tokenize(term)
    phrase = " " + " ".join(tokens) + " "
    domains = Counter(host(r["url"]) for r in organic)
    cited = list(dict.fromkeys(host(link) for link in links))
    titled = [r for r in organic if r.get("title")]
    return dict(
        pages=len(organic),
        domains=len(domains),
        titled=len(titled),
        title_matches=sum(
            bool(tokens) and phrase in " " + " ".join(tokenize(r["title"])) + " "
            for r in titled
        ),
        own_index=next(
            (i for i, r in enumerate(organic, 1) if owned(host(r["url"]))), None
        ),
        cited=any(map(owned, cited)),
        citation_domains=cited,
        also_organic=[domain for domain in cited if domain in domains],
        peers=[
            dict(domain=d, pages=n) for d, n in domains.most_common() if not owned(d)
        ],
        owner=owner,
    )


MEASUREMENTS = (
    "volume",
    "difficulty",
    "cpc_usd",
    "global_volume",
    "trend",
    "trend_signal",
    "intent",
)


def fill_measurements(base, reference, reference_id):
    """An optional exact-text left join. Never overwrite reported zero, spelling or attribution."""
    index = {}
    for candidate in reference["rows"]:
        term = candidate["query"]
        index[term] = candidate if term not in index else None
    rows = []
    improved = ambiguous = 0
    for item in base["rows"]:
        term = item["query"]
        other = index.get(term)
        if not other:
            ambiguous += int(term in index)
            rows.append(item)
            continue
        extras = {
            k: other[k]
            for k in MEASUREMENTS
            if item.get(k) in (None, "", []) and other.get(k) not in (None, "", [])
        }
        if extras:
            improved += 1
            rows.append(
                dict(
                    item, **extras, filled_row=other["row"], filled_fields=list(extras)
                )
            )
        else:
            rows.append(item)
    info = reference["source"]
    join = dict(
        id=reference_id,
        provider=info["provider"],
        observed=info["observed"],
        locale=info["locale"],
        improved=improved,
        ambiguous=ambiguous,
    )
    return dict(base, source=dict(base["source"], measurements=join), rows=rows)
