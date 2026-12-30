"""Interpretable local concept vectors, first-party landing evidence and project feedback."""
from collections import Counter, defaultdict
from math import sqrt, log1p
from seo_analysis.research.keyword_signals import topic_words
from seo_analysis.research.topic_relevance import clean

CONCEPTS = {
    "Business software": "automation|workflow|bpms|erp|crm|اتوماسیون|کارتابل|بایگانی|دبیرخانه|مکاتبات|گردش کار|فرایند|مدیریت اسناد",
    "Software development": "programming|developer|code|python|javascript|api|libraries|compiler|برنامه نویسی",
    "Software": "software|saas|نرم افزار|نرمافزار|سیستم|platform|application",
    "Food and baking": "baking|bread|baker|sourdough|flour|recipe|recipes|cookies|dough|cake|cooking|آشپزی|نان|کیک|آرد",
    "Travel": "travel|trips|hotels|hotel|destinations|flights|tourism|itinerary|vacation|tour|هتل|گردشگری|پرواز|سفر|تور",
    "Retail and apparel": "clothing|gear|apparel|fashion|jackets|shoes|لباس|پوشاک|کفش",
    "Learning": "learn|tutorial|course|training|آموزش|دوره",
    "Purchase": "pricing|cost|buy|order|price|خرید|هزینه|قیمت|سفارش",
    "Comparison": "review|best|versus|compare|بهترین|مقایسه",
    "Account access": "portal|login|sign in|ورود|پورتال|رمز عبور",
}
LABELS = {"relevant": 18, "commercial": 26, "irrelevant": -28, "customer": -16, "competitor": -8}
TOPICS = tuple(CONCEPTS)[:6]


def concepts(term):
    value = clean(term)
    return {name for name, words in CONCEPTS.items() if any(" " + w + " " in value for w in words.split("|"))}


def profile(documents, owned, preferences):
    description = preferences.get("", "")
    counts = Counter()
    vocabulary = Counter()
    for text in documents:
        counts.update(concepts(text))
        vocabulary.update(topic_words(text))
    for row in owned:
        counts.update({k: 0.15 for k in concepts(row["query"])})
    for k in concepts(description):
        counts[k] += max(3, len(documents))
    topics = [k for k, _ in counts.most_common() if k in TOPICS][:3]
    return dict(description=description, topics=topics, documents=len(documents), queries=len(owned),
                terms=[w for w, _ in sorted(vocabulary.items(), key=lambda x: (-x[1], x[0])) if len(w)>2][:18],
                corrections=len(preferences)-int("" in preferences))


def expand(report, owned, pages, documents, preferences):
    """Recover differently worded queries only with shared landing and contextual evidence."""
    from seo_analysis.research.keyword_signals import question

    rows = owned["rows"] if owned else []
    context = profile(list(documents.values()), rows, preferences)
    report["business"] = context
    if not rows:
        return
    seed = report["seed"]
    target = topic_words(seed)
    anchors = Counter()
    for row in rows:
        q = row["query"]
        if target <= topic_words(q) and pages.get(q):
            anchors[pages[q][0]["url"]] += 1
    related = []
    for row in rows:
        q = row["query"]
        if target <= topic_words(q) or not pages.get(q):
            continue
        url = pages[q][0]["url"]
        if anchors[url] < 2:
            continue
        tokens = topic_words(q)
        if not ((concepts(q) & concepts(seed) & set(TOPICS)) or
                len(tokens & topic_words(documents.get(url, ""))) >= 2):
            continue
        related.append(row)
    related.sort(key=lambda row: -(row["site_impressions"] or 0))
    for row in related[:75]:
        report["rows"].append(dict(term=row["query"], sources=["Shared landing page"], parents=[],
            variants=[row["query"]], is_question=question(row["query"]), families=0,
            clicks=row["site_clicks"], impressions=row["site_impressions"], adjacent=True))


def rerank(report, preferences):
    """Exact votes carry most weight. Shared non-seed words and concepts transfer weaker votes."""
    seed = report["seed"]
    base = topic_words(seed)
    root = concepts(seed)
    freq = Counter()
    words = {}
    for row in report["rows"]:
        tokens = topic_words(row["term"]) - base
        words[row["term"]] = tokens
        freq.update(tokens)
    def vector(q):
        signals = {t: 1 + log1p(len(words)/(1+freq[t])) for t in words.get(q, topic_words(q)-base)}
        signals.update({"@"+k: 2.0 for k in concepts(q)-root})
        norm = sqrt(sum(v*v for v in signals.values())) or 1
        return {k: v/norm for k, v in signals.items()}
    weights = defaultdict(float)
    for term, label in preferences.items():
        if term and label in LABELS and (base & topic_words(term) or root & concepts(term)):
            for feature, value in vector(term).items():
                weights[feature] += value * LABELS[label]
    for row in report["rows"]:
        term = row["term"]
        anchor = row.setdefault("original_score", row.get("score", 0))
        influence = sum(weights[k]*v for k,v in vector(term).items())
        boost = min(8, max(-8, influence * 0.45))
        if term in preferences:
            boost = LABELS.get(preferences[term], 0) * 2
        fit = min(6, 2 * len(words[term] & topic_words(preferences.get("", ""))))
        row.update(feedback=preferences.get(term, ""), adjustment=round(boost+fit, 1),
                   score=anchor+boost+fit-(12 if row.get("adjacent") else 0))
    report["rows"].sort(key=lambda row: -row["score"])
