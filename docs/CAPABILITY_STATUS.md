# Capability status

**SR2 availability** — Project feedback influences Collect keywords. Topic labels use a limited English and Persian vocabulary. Publisher evidence is sampled, and an unavailable source leaves a gap. Search Console can combine local and fetched days across 24 months.

[Topic research](seo-workspace/PROVIDER_PLAN.md) combines site queries, saved search relationships and public suggestions. Language is optional in Collect keywords. Inspect landing-page coverage and observed domains there. The extension requires a click on each selected results page.

**Live public trials** covered English and Persian suggestions without a country hint. Additional surfaces share a Google endpoint. GSC comparison used saved observations. No independent monthly volume or ranking guarantee follows from these trials.

**Data providers** — Google autocomplete, Wikidata, Stack Exchange, Google Search Status, Wayback availability and Google Public DNS returned public test responses. Bing and Yandex aggregate CSV analysis is fixture-tested. Authenticated API sync for these two remains pending. [Inventory](seo-workspace/PROVIDER_INVENTORY.csv)

## Current SR2 audit evidence

| Capability | Verified scope |
|---|---|
| Live sitemap and search traffic | 224 unique sitemap URLs compared independently against the XML and saved GSC data. The earlier 100-page test below was a sample. |
| Store crawling | 521 local pages fetched. Separately, 12,000 product URLs discovered and a 50,000-page configuration accepted. A run can still stop on time, request or discovery constraints. |
| AI and browser checks | Seven agent policies evaluated from robots.txt independently of the optional llms.txt probe. Offline JS replay tested on controlled scripts. Actual indexing is unknown. |
| Prioritization and scoring | Fixture calculations verified. Commercial signals are estimates. Historical click changes cannot establish causation. |

[Audit details](seo-workspace/SR2_SITE_AUDIT.md) · [Verification record](seo-workspace/TEST_LOG.md)

## Earlier capability inventory

What is available offline, what is verified with fixtures, and what has actually been run live. **Authentication is not retrieval, and retrieval is not publishing** — each is recorded separately below. Status as of 2026-11-28.

**How to read a row:** *wired* means the code path exists and runs; *fixture-verified* means tests exercise it against fixtures; *live-verified* means it has been observed against the real provider. A row can be wired and fixture-verified while its live check is still pending — that combination is the normal state for a provider nobody has connected yet.

**This is a register, not a task list.** Every *Pending* row has its owner check in [MANUAL_AUDIT_LOG.md](MANUAL_AUDIT_LOG.md) — the Connected Google checkpoint for Search Console, GA4, PageSpeed, CrUX and Sheets; the Research source checkpoint for Brave and public feeds; the delivery-plan checkpoints for WordPress and browser capture. When a check passes, promote the row here with the date and environment.

| Capability | Offline | Fixture-verified | Live-verified | Notes |
| --- | --- | --- | --- | --- |
| Website audit and crawl | Yes | Yes | **Yes** | 100-page sample on samatoos.ir; one noindex page excluded |
| Snapshot technical checks | Yes | Yes | Not applicable | Offline by design; makes no requests |
| Snapshot comparison | Yes | Yes | Not applicable | Needs two runs of the same origin |
| Review queue | Yes | Yes | Not applicable | Decisions stored per project, rule and page |
| HTML report, page CSV, bundle | Yes | Yes | Not applicable | Verified on the saved 5- and 100-page runs |
| Excel workbook from imported files | Yes | Yes | Not applicable | — |
| Content research from imported samples | Yes | Yes | Not applicable | Persian fixtures |
| Local build QA (static) | Yes | Yes | Not applicable | Also exercised in CI against a local HTML file |
| Local Lighthouse run | Yes | Yes | **Yes** | Lighthouse 13.6 and Chromium 156 on a loopback build |
| Chromium capture, axe checks | Yes | Yes | **Yes** | axe-core 4.11.1; skipped when no system Chromium is present |
| MCP stdio server | Yes | Yes | **Yes** | Client subprocess, allowlist and derived runs verified |
| Search Console — file import | Yes | Yes | Not applicable | — |
| Search Console — API fetch | Needs connection | Yes | **Pending** | Mocked pagination, quotas and partial pulls only |
| Search Console — URL Inspection | Needs connection | Yes | **Pending** | Requires a real property |
| GA4 — API fetch | Needs connection | Yes | **Pending** | Mocked quota and missing-value cases only |
| PageSpeed Insights | Needs key (optional) | Yes | **Partial** | A keyless live request returned HTTP 429 |
| CrUX | Needs key | Yes | **Pending** | Requires an API key |
| Google Sheets publish | Needs connection | Yes | **Pending** | Literal cells, retry and duplicate avoidance mocked |
| Brave Search sampling | Needs key | Yes | **Pending** | Needs a plan that permits storing results |
| Public RSS/Atom feed | Yes | Yes | **Pending** | The cloud environment could not open a direct connection |
| WordPress inventory | Public reads | Yes | **Pending** | Authenticated reads need an Application Password |
| Desktop launcher, Windows | Not applicable | Yes | **Pending** | Unit-tested dispatch; not run on Windows here |

## What "pending" means here

Pending means the code path exists, is covered against fixtures, and has **never been observed against the real provider**. Do not read those rows as working integrations. When an owner runs one, record the date, environment, source and outcome in [MANUAL_AUDIT_LOG.md](MANUAL_AUDIT_LOG.md) and promote the row.

## Known limits that are not defects

- A capped crawl leaves pages unassessed; the UI says so and comparison marks them rather than calling them fixed.
- A capability absent from a sample is not evidence of absence — research states this wherever samples are compared.
- Similarity is not cannibalisation, and Clarity of field versus lab metrics is preserved separately.
- Google may omit rows (anonymised or low-volume queries); a missing row is never treated as zero.