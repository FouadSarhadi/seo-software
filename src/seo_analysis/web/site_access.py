"""Observed site access. Evaluate the saved policy, never impersonate a third-party crawler."""

from urllib.parse import urlsplit

from seo_analysis.web.transport import BudgetExceeded, ScopeError

AGENTS = (
    (
        "ChatGPT-User",
        "User requests. A disallow does not prove that a person-triggered visit will fail.",
    ),
    ("OAI-SearchBot", "OpenAI search crawler."),
    ("Googlebot", "Google Search discovery, including its AI search features."),
    (
        "Google-Extended",
        "Content use for some Google AI products. This does not control Google Search.",
    ),
    ("GPTBot", "OpenAI model development. Independent of ChatGPT search."),
    ("PerplexityBot", "Perplexity search crawler."),
    ("Bingbot", "Bing search crawler."),
)
SEARCH_AGENTS = ("OAI-SearchBot", "Googlebot", "PerplexityBot", "Bingbot")


def access_rules(policy, url):
    if not policy.available:
        return {}
    result = {}
    for token, _ in AGENTS:
        allowed, rule = policy.check(url, token)
        result[token] = dict(allowed=allowed, rule=rule)
    return result


def guide_probe(fetcher, origin):
    """One optional same-origin file after the page budget. No recursive requests."""
    base = urlsplit(origin)
    url = f"{base.scheme}://{base.netloc}/llms.txt"
    result = dict(url=url, state="unknown", status=None)
    try:
        response = fetcher.get(url, follow_redirects=False)
    except (ScopeError, BudgetExceeded):
        return result
    code = response.final_status
    result["status"] = code or None
    if response.redirect_note.startswith("blocked_robots"):
        result["state"] = "restricted"
    elif code in (404, 410):
        result["state"] = "missing"
    elif code in (301, 302, 303, 307, 308):
        result["state"] = "redirect"
    elif code == 200 and not response.truncated and not response.error:
        raw = response.text.lstrip("\ufeff \t\r\n")
        if raw and not ("html" in response.content_type.lower() or raw.startswith("<")):
            result["state"] = "found" if raw.startswith("# ") else "review"
        else:
            result["state"] = "review"
    return result
