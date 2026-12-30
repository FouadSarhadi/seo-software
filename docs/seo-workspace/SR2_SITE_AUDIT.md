# SR2 • 02 • Site Audit

## Reference and acceptance path

The six supplied captures from Pip-Site-Audit-20261230 and the walkthrough are the primary reference. Keep the project menu and the Site Audit entry in the SEO rail. Do not copy the example site's metrics, commercial integrations or account notices.

| Capture | Structure and action | Source and check |
|---|---|---|
| 222114 | Site Audit opens a searchable, sortable project table with a create action, last update, crawl coverage, Site Health, AI Search Health, Errors, Warnings, Crawlability, HTTPS, more themes, settings and paging. Choose the project name for its overview. | Latest saved audit in each project, clear setup for an empty project. Identify limited runs. Never treat an unobserved site as healthy. |
| 222115 | Site and crawl selector, setup and rerun, PDF, export, Share, settings and seven primary tabs. Overview has adjoining half gauges, page mix and blocked-agent card. | Verify category totals against observed pages. Show the last comparable crawl when available. A proprietary top-decile benchmark needs external evidence. |
| 222117 | Errors and Warnings with history on the left. Top issues with affected counts and How to fix on the right. View all issues leads to the full report. Thematic reports below. | Counts of observations can exceed counts of issue types. Coverage and notices remain visible. Show a gap if a theme needs separate measurements. |
| 222118 | Issues has keyword search, topic and severity counts, a With issues state, colored groups and issue rows. The count goes to affected URLs. | Distinguish new, persistent and unassessed observations. Compare only compatible saved crawls. Keep review and exclusion choices reversible. |
| 222120 | All issues, selected issue and severity, How to fix, failed and successful checks, Issues and Hidden rows, search, sort, status, discovery time, outbound URL, View broken links and paging. | Test two 404s with inbound source URLs. Unchecked pages never count as successes. Retain origin scope, review history, evidence and repair verification. |
| 222121 | Two-column About the issue and How to fix panel, with a share action. | Use specific guidance for 4XX, source links, access and metadata. Share via a user-controlled local handoff. No automatic upload or email. |

The job of a crawler is to report what it actually received. A missing robots observation is different from an observed 404. Check rules for each token against each observed URL, including allows, disallows and missing coverage. A directive match is not proof of live access by a third party. A private or intentionally blocked path can be correct. Never change the audited site.

## Behavior references

- [Site Audit Overview](https://www.semrush.com/knowledge-base/en/articles/18179407-site-audit-overview-report), [issue review](https://www.semrush.com/knowledge-base/en/articles/18179420-reviewing-your-site-audit-issues), [Site Health](https://www.semrush.com/knowledge-base/en/articles/18623993-how-is-site-health-score-calculated-in-the-site-audit-tool) and [AI Search Health](https://www.semrush.com/knowledge-base/en/articles/18184319-ai-search-health-in-site-audit) define the reference workflows. Sherlock uses its own documented measurements.
- [RFC 9309](https://www.rfc-editor.org/rfc/rfc9309) covers crawler rules. [Google-Extended](https://developers.google.com/crawling/docs/google-extended) does not control inclusion in Google Search. [OpenAI bots](https://platform.openai.com/docs/bots) distinguishes search, training and requests initiated by a person. [llms.txt](https://llmstxt.org/) is a proposed guide, separate from access policy.

## Implemented measurements

Site Health averages direct assessed URLs, HTTP failures and redirects. Model 2.0 subtracts only the largest penalty from 100. Errors cost 100, notices zero. Warnings cost 10 for missing descriptions, 15 for slow responses, 20 for invalid markup or redirects, 35 for title or canonical issues, 40 for mixed content, 50 for noindex and 25 otherwise. Historical reports use the same model, so scores can change without new crawls. Blocked or unmeasured URLs are omitted. A limited crawl cannot show a perfect Site Health score. Exclude check changes the project totals across saved reports. Hide affects visibility for the current evidence and preserves the score.

AI Search Health is the share passing the fixed readiness checks shown in How it works. Missing crawler policy coverage leaves the gauge blank. A missing optional llms.txt is a notice. A disallow for a training bot alone cannot lower readiness. A fresh crawl is needed for timing and agent evidence. JS Impact uses automatic offline replay or a saved manual comparison. Performance timing measures the final response headers from this computer.

Issue totals count affected URLs per check and unique broken source and destination pairs. The Errors filter counts issue types. Progress uses up to 12 matching runs. Compare Crawls retains the underlying crawl findings and separate link, markup and duplicate comparisons. CSV and Excel report observed findings. GSC values use exact URL matches from a compatible saved Web snapshot, with ambiguous page days omitted. Share copies text locally. PDF opens browser print. No external sharing, benchmark, Copilot or Looker account is implied.

## Website sampling and URL attribution

A Website crawl with Follow internal links starts at the entered address. When a sitemap is available, discovery reads a bounded set of candidates and alternates between child maps. The optional GSC setting reserves up to one quarter of the page budget for clicked, same-origin URLs also present in the map. Query strings, fragments and off-site targets are excluded from priority selection. Only enabling both Explore beyond sitemap and Prioritize GSC pages allows clicked paths outside the map into this sample. A verification recrawl reuses the saved priorities. Choose Sitemap and enter the index URL for a map-wide check with a sufficient page budget.

The initial HTTP response and final response can differ. Issue details and exports separate source traffic from the final URL or a single declared canonical. These are exact matches in the same dated Web snapshot. A declared canonical is a site preference. It does not establish Google's selected canonical. Page totals and property-level totals may differ. Never sum issue rows to estimate site traffic.

A low extracted-text ratio is a notice. Check extraction and template overhead before considering any content changes. It has no score penalty. The AI readiness score also requires an H1 in the fetched HTML, so it can fall even when all search crawlers are allowed.

## Diagnosing a new crawl

- **Issues** groups repeated findings on at least two pages by shared layout and selector. Inspect the examples before treating the group as one template fix. Filter the affected pages and export the selection.
- **Priority** starts with severity and adds up to 20 points for clicks, 10 for impressions and 10 for commercial signals from the URL or structured data. Traffic uses a logarithmic scale relative to observed pages. Missing evidence earns no boost. A commercial hint does not establish sales or revenue.
- **Explore beyond sitemap** reserves up to one fifth of a full queue for canonical targets, prioritized GSC paths and internal links within the existing page limit. Website mode can follow links when no map is available. Review discovery routes in Crawled Pages. A listed URL without an observed incoming link is a possible orphan within the sample. Check wider coverage before drawing conclusions.
- **Automatic JS checks** defaults to Off. Select 1, 3 or 5 eligible pages and start a new crawl. JS Impact compares delivered HTML with an offline browser replay using up to five same-origin scripts per page. Inspect skipped scripts and errors. Pages requiring remote APIs, delayed content or third-party assets may need a manual comparison.
- **Overview** separates equal-weight technical health from health weighted by clicks on matched pages with positive traffic. **Progress** compares URLs in consecutive comparable crawls at least a week apart. A refreshed GSC import can contribute to trends. Strict repair comparisons still require matching priority sources. Seven observed days on either side of the later crawl, excluding its date, are required per URL. Median changes in weekly clicks by score direction are descriptive. These weights remain provisional until validated across real projects.

## Store crawls and AI access

In Site Audit, open the project settings gear and enter a positive **Page limit**. For example, enter 25000 to request up to 25,000 pages. The starting value is 100. The page count is a ceiling, not a guarantee of complete coverage. Website mode includes the starting page. Use Sitemap for a specific product map. The request budget grows with the count, and the time budget scales up to 24 hours. Rate limits, depth, robots rules, large sitemap files and available resources can still restrict coverage. Check the observed count and warnings. Split very large catalogs by child sitemap where needed.

**AI crawler checks · Always on** evaluates robots.txt rules for seven agents for each observed URL. Open Overview → AI Search Health to see the results. This evaluates declared access and cannot prove actual visits or indexing. **Check /llms.txt after the crawl** requests a separate optional file. Leaving it unchecked preserves AI policy checks.
