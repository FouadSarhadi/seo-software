# SEO Studio | SR delivery roadmap

This supersedes the sequencing and architecture in DS-implementation-plan.html. Keep that research, its metric definitions and supplier evaluations as evidence. DS remains the legacy product. SR at 749aabf records the end of the first four phases. All new product work belongs in Studio.

## What decides a feature

Start with the [atlas](index.html), sidebar variant 1 and the applicable screen state. Record capture ID, zones, tab order, control, action contract, inputs, expected result, failure and return path before choosing a service. Treat alternative menus as evidence, not additional destinations. The archive contains 42 states across 24 families and 29 destinations. The 28 action contracts and nine journey steps are the workflow baseline. The 143 unresolved control labels among 900 need runtime or manual evidence before assigning behavior.

For each report keep separate counts for navigation, layout, confirmed interactions, verified calculations and available data. Aim for full coverage of observable behavior. A route, placeholder or link to an older tool earns no report completion credit. Compare screenshots at recorded widths, zoom and scope, run each journey with two datasets, and reconcile filtered exports against raw rows independently. Test empty, unavailable, partial, failed and measured zero separately.

## Review of delivered work

| Phase | Retain | Change |
| --- | --- | --- |
| 1 | Versioned inventory, hashes, verifier, journeys and action contracts | Treat DS handoffs as proposals. Link each implementation test to an observed state. |
| 2 | Report URLs, validated bundles, checksums, evidence links and safe exports | Replace nested task navigation. Split report-specific queries from the shared HTTP dispatcher. |
| 3 | Crawl runner, saved audits, evidence, comparisons, GSC and GA4 summary readers | Rebuild setup, job status, findings, page detail and traffic connections inside Studio. Keep query and landing-page grain explicit. |
| 4 | Persian normalization, keyword catalogs, lists, tags and dated campaign observations | Add shared scope, drill-down return state and explicit coverage. Imported checks do not establish live tracking. |

## Architecture and storage decisions

Studio owns its launcher, root route, shell, project creation and portfolio. It currently uses the shared FastAPI host for local request checks, jobs, storage and auxiliary tools. The original launcher still renders the workbench. Its routes remain reachable in Studio during migration and use the Studio workspace. Avoid adding product features to workbench.html. Extract host services behind report-specific interfaces, then register only Studio routes in its process. Keep the CLI and collectors usable without UI dependencies.

Keep SQLite for local project/target relationships, indexed run history, lists and campaigns. Keep immutable artifacts for raw evidence and versioned imports. Studio defaults to the SEOStudio user data folder with separate data and exports. No copying, deletion or compatibility migration of legacy test data. Existing schema initialization is shared for now. Before changing shared tables, split Studio migrations and test fresh initialization, interrupted imports and restart. Account credentials require a separate namespace review before live connectors.

Introduce stable project and target IDs before rename or multi-target comparisons. Current names are keys. Add indexed facts only when a report needs them. Each observation must identify source run and row, collection time, requested and effective market, engine, language, device and sample depth where applicable. Preserve original query and normalized key. Deduplicate within source and scope. Store derived measures with formula version and coverage. A partial sample cannot establish global absence.

## Delivery order

| Stage | Workflow and reuse | Data and architecture needed | Exit evidence |
| --- | --- | --- | --- |
| 4A launched | Projects, Dashboard and first-level report navigation using shared readers | Fresh Studio workspace, separate render template, scoped project links | Installed app matches all variant 1 groups and labels, creates a target, reopens and imports a fixture |
| 4B next | Finish the three atlas journeys starting with Dashboard 40, Site Audit 42 and Keyword Overview 22. Reuse runner, history, keyword store and traffic readers | Native setup, job progress, cancel/retry, evidence, project/target selection, market context and return URLs. Extract reusable host services. Replace transitional tool links | Complete each journey without entering the workbench. Check two projects, scope switches, capped runs, failed jobs, back navigation and exported rows |
| 5 | Domain Overview, both Organic Rankings views, Top Pages, Compare Domains and Keyword Gap | Index verified observation bundles by scoped query, date, domain and URL. Define host/subdomain rules and common sample denominator | Hand-count intersections, missing ranks, duplicate URLs, page totals and changes on two dated samples. Reject mixed scopes |
| 6 | Sources Overview, Backlinks, Referring Domains, Backlink Gap, Backlink Audit and Link Building | Reuse crawler and imports. Add source-target edges, anchor, attributes, retrieval status and dated snapshots | Reconcile page and domain totals, redirects, duplicates and gap sets. Never infer lost links from incomplete recrawls |
| 7 | Strategy, Topic Research, Content Template, Writing Assistant and On Page SEO Checker | Reuse clusters, brief sources, checks and task history. Persist draft revisions, target pages and evidence | Trace Persian and English terms to briefs, edits and rechecks. Verify task state and exports across restarts |
| 8 | Sensor, rank and extension-related workflows, final coverage review | Define repeatable panel, volatility formula and supported browser boundaries. Run offline fixture packs | Replay every supported contract. Publish per-screen gaps, screenshot comparisons and export checks. Keep unsupported proprietary metrics unavailable |
| 9 last | Iran VPS collection and calibration | Versioned collector handoff, allowed sources, schedule, quotas, retries, market validation and dated raw captures | Compare matched live samples with manual observations. Test outages, localization fallback, stale results, duplicate delivery and offline replay before scheduling |

No required paid data service. Evaluate optional providers against observed coverage, terms and cost before enabling them. Keep owned traffic separate from sampled competitor visibility. Do not equate a local score or a sampled link graph with a proprietary index.
