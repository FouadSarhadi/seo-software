"""Topic triage across site queries and observed search relationships."""
from collections import Counter, defaultdict, deque
from math import log1p
import re
from urllib.parse import urlsplit

from seo_analysis.research.keyword_signals import question, suggestion_key, topic_words

GROUPS = {
    "Buy": "خرید|قیمت|هزینه|فروش|سفارش|دمو|تعرفه|buy|pricing|price|cost|demo|purchase",
    "Compare": "بهترین|مقایسه|جایگزین|مزایا|best|compare|comparison|alternatives|reviews",
    "Product": "نرم افزار|نرمافزار|سیستم|سامانه|برنامه|تحت وب|ابری|آنلاین|ماژول|software|system|platform|cloud|online|web based",
    "Access": "ورود|لاگین|پورتال|پرتال|رمز عبور|پنل|login|sign in|portal|password",
    "Organization": "وزارت|وزارتخانه|شهرداری|آموزش و پرورش|دانشگاه|اداره کل|استانداری|دانشکده|فرمانداری|ministry|municipality|university",
}
MODES = ("auto", "commercial", "learn", "all")


def clean(value):
    return " " + " ".join(re.findall(r"[^\W_]+", suggestion_key(value).replace("‌", " "))) + " "


def terms(value):
    return [clean(t) for t in re.split("[،,|\n]", value) if t.strip() and clean(t).strip()]


def signals(term, seed):
    text = clean(term)
    return {label for label, phrases in GROUPS.items()
            if any(clean(p) in text and clean(p) not in clean(seed) for p in phrases.split("|"))}


def rank(term, seed, goal, prefer, avoid, impressions, families):
    tags = signals(term, seed)
    text = clean(term)
    extra = topic_words(term) - topic_words(seed)
    intent = next((k for k in GROUPS if k in tags), "Learn" if question(term) else "Topic")
    brand = "Organization" in tags or "Access" in tags
    # Multi-word modifiers without an identifiable task are weaker commercial evidence.
    focused = goal == "commercial"
    score = 3 * log1p(min(100000, impressions or 0)) + 2 * min(families, 3)
    if goal != "all":
        if brand:
            score -= 48
            intent = "Access" if "Access" in tags else "Organization"
        if goal == "learn":
            score += 32 if question(term) else 0
        else:
            score += (16 if focused else 9) * bool(tags & {"Buy", "Compare"})
            score += (13 if focused else 6) * ("Product" in tags)
            if focused:
                score -= 5 * max(0, len(extra) - 2)
                if not tags and extra:
                    score -= 10
    if any(t in text for t in prefer):
        score += 120
        intent = "Preferred"
    if any(t in text for t in avoid):
        score -= 160
        intent = "Deprioritized"
    return round(score, 3), intent


def traverse(seed, captures, goal, prefer, avoid):
    """Follow local Google relationships only. Keep cycles out of the queue."""
    graph = defaultdict(list)
    for record in captures:
        graph[suggestion_key(record["query"])].append(record)
    targets = topic_words(seed)
    queue = deque([(seed, 0)])
    seen = {suggestion_key(seed)}
    links = []
    domains = Counter()
    while queue:
        parent, depth = queue.popleft()
        for item in graph[suggestion_key(parent)]:
            hosts = {urlsplit(row["url"]).hostname for row in item.get("organic", [])}
            domains.update(h for h in hosts if h)
            for field, label in (("related", "Google related"), ("questions", "Google questions")):
                for child in item.get(field, []):
                    key = suggestion_key(child)
                    if not key or key in seen or len(child) > 512:
                        continue
                    overlap = len(targets & topic_words(child))
                    if not overlap or (overlap < len(targets) and not any(t in clean(child) for t in prefer)):
                        continue
                    seen.add(key)
                    links.append((child, parent, item.get("source_label") or label))
                    _, reason = rank(child, seed, goal, prefer, avoid, None, 0)
                    if depth < 3 and reason not in ("Access", "Organization", "Deprioritized"):
                        queue.append((child, depth + 1))
                    if len(links) >= 500:
                        return links, domains
    return links, domains


def prioritize(report, captures, goal="auto", focus="", exclude="", pages=None):
    if goal not in MODES or len(focus) + len(exclude) > 500:
        raise ValueError("Check topic preferences.")
    seed = report["seed"]
    prefer, avoid = terms(focus), terms(exclude)
    rows = {r["term"]: r for r in report["rows"]}

    def entry(term):
        return rows.setdefault(term, dict(term=term, sources=[], parents=[], variants=[term],
                                          is_question=question(term), clicks=None, impressions=None, families=0))

    for item in report.get("local", []):
        entry(item["query"]).update(clicks=item["site_clicks"], impressions=item["site_impressions"])
    for row in rows.values():
        if row["impressions"] is not None and "Search Console" not in row["sources"]:
            row["sources"].append("Search Console")
    if goal == "auto":
        count = sum(bool(signals(r["term"], seed) & {"Product", "Buy", "Compare"})
                    for r in rows.values() if r["impressions"] is not None)
        goal = "commercial" if count >= 3 else "general"
    links, domains = traverse(seed, captures, goal, prefer, avoid)
    for term, parent, label in links:
        row = entry(term)
        if label not in row["sources"]:
            row["sources"].append(label)
        if parent not in row["parents"]:
            row["parents"].append(parent)
        row["is_question"] |= label == "Google questions"
    groups = Counter()
    destinations = Counter()
    for term, row in rows.items():
        row["score"], row["intent"] = rank(term, seed, goal, prefer, avoid, row["impressions"], row["families"])
        groups[row["intent"]] += 1
        matches = (pages or {}).get(term, [])
        row["landing"] = matches[0]["url"] if matches else ""
        row["page_count"] = len(matches)
        if matches:
            destinations[row["landing"]] += 1
    ranked = sorted(rows.values(), key=lambda r: (-r["score"], len(r["term"]), r["term"]))
    report.update(rows=ranked, local=[], focus=focus, exclude=exclude, goal=goal,
                  questions=sum(r["is_question"] for r in ranked), groups=groups.most_common(),
                  destinations=destinations.most_common(10), domains=domains.most_common(10),
                  relationships=sum(label in ("Google related", "Google questions") for _, _, label in links))


def news(seed, language):
    """Bounded public headlines. Never treat article titles as keyword suggestions."""
    import requests
    from defusedxml import ElementTree as ET
    from defusedxml.common import DefusedXmlException

    params = {"q": seed}
    if language:
        params["hl"] = language
    try:
        endpoint = "https://news.google.com/rss/search"
        with requests.get(endpoint, params=params, stream=True, timeout=(3, 7), allow_redirects=False) as initial:
            if initial.is_redirect:
                target = initial.headers.get("Location", "")
                if not target.startswith(endpoint + "?"):
                    return None
                response = requests.get(target, stream=True, timeout=(3, 7), allow_redirects=False)
            else:
                response = initial
            with response:
                return parse_news(response, seed)
    except (requests.RequestException, ET.ParseError, DefusedXmlException, ValueError):
        return None


def parse_news(response, seed):
    from defusedxml import ElementTree as ET
    if response.status_code != 200:
        return None
    raw = bytearray()
    for chunk in response.iter_content(16384):
        raw.extend(chunk)
        if len(raw) > 2000000:
            return None
    root = ET.fromstring(bytes(raw))
    if root.find("channel") is None:
        return None
    # Keep effective edition separate from the search location.
    from urllib.parse import parse_qs
    edition = parse_qs(urlsplit(response.url).query).get("ceid", ["unspecified"])[0]
    headlines = {}
    for article in root.findall("./channel/item"):
        title = (article.findtext("title") or "").strip()[:400]
        if not title or not topic_words(seed).intersection(topic_words(title)):
            continue
        headlines.setdefault(clean(title), dict(edition=edition, title=title, publisher=article.findtext("source") or "",
                                                date=article.findtext("pubDate") or ""))
    return list(headlines.values())[:20]
