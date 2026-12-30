"""Plain-language explanations of Sherlock's observed Site Audit checks."""

from dataclasses import dataclass


@dataclass(frozen=True)
class Check:
    title: str
    severity: str
    category: str
    about: str
    fix: str
    ai: bool = False
    unit: str = "page"


ERROR, WARNING, NOTICE = "Errors", "Warnings", "Notices"
SEVERITIES = (ERROR, WARNING, NOTICE)

CHECKS = {
    "crawl.client_error": Check(
        "returned 4XX status code",
        ERROR,
        "Crawlability",
        "A server rejected a request or could not find a URL. A 404 or 410 often means the page was moved or removed. A 401, 403 or 429 may reflect access controls or rate limits.",
        "Open the URL and check its status. Use View broken links to find the referring pages. Restore missing content or change links to the correct destination. Use a permanent redirect only for a real replacement. For permission or rate errors, review server logs before editing links.",
        True,
    ),
    "crawl.server_error": Check(
        "returned 5XX status code",
        ERROR,
        "Crawlability",
        "The server failed to serve a request. Temporary overload, maintenance or an application fault may be involved.",
        "Check the response and logs at the crawl time. Fix the failing route or service, then retry a small crawl when the site is stable.",
        True,
    ),
    "crawl.fetch_error": Check(
        "could not be fetched",
        ERROR,
        "Crawlability",
        "Sherlock did not receive a usable response. This does not establish that the URL is broken for everyone.",
        "Check DNS, the TLS certificate, server logs and reachability from the intended region. Retry after fixing the connection.",
    ),
    "crawl.robots_disallowed": Check(
        "were blocked by robots.txt",
        NOTICE,
        "Crawlability",
        "The crawler respected this site's rules. An intentional restriction can be correct.",
        "Confirm that this path is meant to be public. For an unintended block, review the group for SEOAnalysis and its most specific path rule. Keep private areas protected.",
        True,
    ),
    "crawl.redirect_blocked_robots": Check(
        "redirected to a blocked URL",
        NOTICE,
        "Crawlability",
        "The redirect destination fell under a robots restriction.",
        "Review the destination and the applicable rule. Only change a restriction if that destination should be crawled.",
        True,
    ),
    "crawl.redirect_blocked_external": Check(
        "redirected outside the audit",
        NOTICE,
        "Crawlability",
        "The next address is outside the selected origin. Sherlock stopped following the redirect.",
        "Check the destination. If this is the site's canonical host, start a separate audit at that origin.",
    ),
    "crawl.non_html": Check(
        "returned non-HTML content",
        NOTICE,
        "Crawlability",
        "This response could be a document or media asset. HTML checks do not apply.",
        "Confirm the URL and response type. Keep non-page assets out of your HTML sitemap when appropriate.",
    ),
    "seo.redirect": Check(
        "redirected",
        WARNING,
        "Crawlability",
        "Internal links or sitemap entries may still point to an older address.",
        "Point links and the sitemap to the final canonical URL. Keep intentional redirects that still serve users.",
    ),
    "seo.noindex": Check(
        "have a noindex directive",
        WARNING,
        "Crawlability",
        "The response asks search engines to leave this page out of their index.",
        "Check the robots meta tag and HTTP headers. Remove noindex only from pages intended for search, then verify the live response.",
        True,
    ),
    "seo.canonical": Check(
        "have Canonical URL issues",
        WARNING,
        "Meta tags",
        "The declared canonical is missing, ambiguous or points to a destination needing review.",
        "Choose the preferred indexable URL, align HTML and HTTP canonical declarations and link to that URL directly.",
        True,
    ),
    "seo.missing-title": Check(
        "have no title",
        WARNING,
        "Meta tags",
        "The returned HTML has no usable title. It can be difficult to identify the subject in search results.",
        "Add a short, distinct title in the head of the page. Describe the main topic and check the returned HTML after publishing.",
        True,
    ),
    "seo.missing-meta": Check(
        "have no meta description",
        WARNING,
        "Meta tags",
        "The response lacks a description for a possible search snippet.",
        "Write a helpful summary for this page in a single meta description. Search engines may choose a different snippet.",
    ),
    "seo.missing-h1": Check(
        "have no H1",
        NOTICE,
        "Content",
        "The HTML has no top-level heading identifying the page.",
        "Make the main topic easy to identify with a descriptive visible heading. Check the rendered page if headings depend on scripts.",
        True,
    ),
    "seo.multiple-h1": Check(
        "have multiple H1 headings",
        NOTICE,
        "Content",
        "Several top-level headings may make the outline harder to follow.",
        "Review the heading hierarchy and use subheadings for supporting sections. Multiple H1s alone do not establish a penalty.",
    ),
    "content.extraction": Check(
        "need content review",
        NOTICE,
        "Content",
        "The response contained little readable text, required a fallback selector or was truncated.",
        "Compare the original HTML with the browser version in JS Impact. Check for loading errors, overlays and excessive markup before rewriting the page.",
        True,
    ),
    "content.overlap": Check(
        "have similar content",
        NOTICE,
        "Content",
        "The local text comparison found pages that may serve the same purpose.",
        "Review the duplicate groups. Consolidate true duplicates or differentiate useful pages. Preserve intentional regional versions.",
    ),
    "content.low_ratio": Check(
        "have a low text to HTML ratio",
        NOTICE,
        "Content",
        "Extracted main text is below 10% of the received HTML by character count. This is a review signal only and does not lower Site Health. Templates, scripts and extraction choices affect it.",
        "Check the rendered page and the extracted text. Remove unnecessary markup or make useful content accessible in HTML. Do not add filler to raise the ratio.",
        True,
    ),
    "content.title_h1": Check(
        "use the same title and H1",
        NOTICE,
        "Content",
        "The title and main heading contain the same wording. This may be intentional.",
        "Keep both if they describe the page clearly. Add context to the title only if it helps someone choose this result.",
    ),
    "links.broken": Check(
        "are broken",
        ERROR,
        "Internal linking",
        "A link on a crawled page points to an observed 4XX or 5XX response. The same source and destination count once.",
        "Open the referring page and locate the anchor. Correct the link, remove it if obsolete or restore the destination. Recrawl the source and destination together.",
        False,
        "internal link",
    ),
    "markup.invalid": Check(
        "have invalid JSON-LD",
        WARNING,
        "Markup",
        "A structured data block could not be parsed as JSON.",
        "Open Markup for the affected page and fix the syntax. Validate the published code and rerun the crawl.",
        True,
    ),
    "https.mixed": Check(
        "reference HTTP assets",
        WARNING,
        "HTTPS",
        "An HTTPS page references one or more assets over unencrypted HTTP.",
        "Update usable asset URLs to HTTPS and replace resources that cannot be served securely. Check the browser console for blocked requests.",
    ),
    "performance.slow": Check(
        "took over one second to respond",
        WARNING,
        "Performance",
        "The final HTML request took over 1,000 ms to receive response headers in this crawl. This is a sample from the crawler's location.",
        "Retest, then review server response time, caching and expensive backend operations. Check field performance before drawing conclusions about users.",
    ),
    "ai.search_blocked": Check(
        "match search crawler disallow rules",
        NOTICE,
        "AI Search",
        "At least one configured search token matched a disallow rule for this URL. Training and user-request tokens are reported separately.",
        "Check the listed rules and decide whether each URL should be public. Only adjust the relevant bot group and path when a restriction is unintended, then rerun Site Audit.",
        True,
    ),
    "ai.llms_missing": Check(
        "has no llms.txt file",
        NOTICE,
        "AI Search",
        "The root file returned 404 or 410. This optional Markdown guide can point agents to useful pages. Its absence does not block crawling or establish an indexing issue.",
        "If useful, publish /llms.txt with a Markdown heading, a short description and links to important public pages. Verify its response. Keep access policy in robots.txt.",
        True,
        "site",
    ),
    "ai.llms_review": Check(
        "returned an unexpected llms.txt response",
        NOTICE,
        "AI Search",
        "The address responded but may contain an HTML fallback, an empty document or a file without a top-level heading.",
        "Open the file to see what is served. If you maintain an optional guide, return plain Markdown at the chosen path.",
        True,
        "site",
    ),
}


def check_for(rule, category="review"):
    if rule in CHECKS:
        return CHECKS[rule]
    return Check(
        "need review · " + rule.partition(".")[-1].replace("_", " ").replace("-", " "),
        {"error": ERROR, "warning": WARNING}.get(category, NOTICE),
        "Crawlability" if rule.startswith("crawl.") else "Other",
        "This check recorded an unexpected result in the saved response.",
        "Open the page evidence, confirm the request and compare with the live response. Correct any unintended configuration and repeat the audit.",
    )
