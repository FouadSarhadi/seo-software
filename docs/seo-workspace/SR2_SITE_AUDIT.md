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

Site Health averages direct assessed URLs, HTTP failures and redirects. A URL scores 0 with an error, 50 with warnings only or warnings and notices, and 100 otherwise. Blocked or unmeasured URLs are omitted. A limited crawl cannot show a perfect Site Health score. Exclude check changes the project totals across saved reports. Hide affects visibility for the current evidence and preserves the score.

AI Search Health is the share passing the fixed readiness checks shown in How it works. Missing crawler policy coverage leaves the gauge blank. A missing optional llms.txt is a notice. A disallow for a training bot alone cannot lower readiness. A fresh crawl is needed for timing and agent evidence. JS Impact requires a saved browser comparison. Performance timing measures the final response headers from this computer.

Issue totals count affected URLs per check and unique broken source and destination pairs. The Errors filter counts issue types. Progress uses up to 12 matching runs. Compare Crawls retains the underlying crawl findings and separate link, markup and duplicate comparisons. CSV and Excel report observed findings. GSC values use exact URL matches from a compatible saved Web snapshot, with ambiguous page days omitted. Share copies text locally. PDF opens browser print. No external sharing, benchmark, Copilot or Looker account is implied.

## Website sampling and URL attribution

A Website crawl with Follow internal links starts at the entered address. When a sitemap is available, discovery reads a bounded set of candidates and alternates between child maps. The optional GSC setting reserves up to one quarter of the page budget for clicked, same-origin URLs also present in the map. Query strings, fragments and off-site targets are excluded from priority selection. A saved GSC report alone never triggers requests to historical URLs. A verification recrawl reuses the saved priorities. Choose Sitemap and enter the index URL for a map-wide check with a sufficient page budget.

The initial HTTP response and final response can differ. Issue details and exports separate source traffic from the final URL or a single declared canonical. These are exact matches in the same dated Web snapshot. A declared canonical is a site preference. It does not establish Google's selected canonical. Page totals and property-level totals may differ. Never sum issue rows to estimate site traffic.

A low extracted-text ratio is a notice. Check extraction and template overhead before considering any content changes. It has no score penalty. The AI readiness score also requires an H1 in the fetched HTML, so it can fall even when all search crawlers are allowed.
