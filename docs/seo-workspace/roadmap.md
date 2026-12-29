# Sherlock | SR delivery roadmap

For current work use the [revised W0–W8 roadmap](REMAINING_ROADMAP.md). The [user guide](Sherlock-Guide.docx) and [testing workbook](Sherlock-Testing-Guide.docx) cover the running application.

Reviewed 12 December 2026 against SR `d32517c`. Final planning baseline for implementation. Navigation and discovery decisions below supersede the earlier toolkit proposal. Keep the DS implementation plan as research, DS as the legacy product, and SR as the new product. [Screen atlas](index.html) · [GSC and GA4 design, evidence and code changes](owned-search.md) · [Verification](#verification)

**The next release should let an analyst find a page losing Google clicks, understand the queries involved, check the page, take action and measure what happened.** It must also work with a crawl alone, GSC alone or imported observations. GA4 adds on-site outcomes. Run on a PC or server in the target country using its normal internet connection. No separate collection host or paid supplier required.

## Toolkit navigation and query discovery

[Toolkit evidence, sources and acceptance tests](search-discovery.md) · [Interactive offline preview](discovery-preview.html)

SEO is one toolkit inside the global application. The toolkit rail reserves SEO, AI, Traffic & Market, Local, Content, Ad, AI PR, Social and Apps. No separate Home or Reports tabs. Projects is the portfolio, Dashboard is the selected project overview, and report actions stay on their originating pages. Use the reference layout wherever captured. The inner menu belongs to the selected toolkit. Reserve the additional toolkit identities without committing to building their reports. Count Sherlock additions separately from the captured SEO baseline.

**Implementation handoff.** Begin with 4B1. Keep the entire 29-destination SEO reference intact. Search Discovery in SEO Extras is one extension. Its [recursive discovery specification](search-discovery.md#recursive-related-search-plan) defines the guided and automatic modes, evidence graph, relevance review, refresh policy, limits and release tests. Start with related searches, then add optional evidence only when useful. Live localization remains last.

## Baseline and product rules

The verified archive has 43 states in 25 captured families. Four additional destinations have menu evidence only. An offline request to every Sherlock destination returned HTTP 200, but **20 of 29** rendered the explicit future-reader message. The remaining nine have some dedicated UI, including Projects. None earns full workflow credit from this test. The 907 control labels include 144 needing more evidence. These are counts of structural evidence, not distinct features.

| Delivered | What survives | What must change |
| --- | --- | --- |
| 1 | Inventory, three menu variants, 28 contracts, nine journey transitions, hashes, metric definitions | Variant 1 drives default navigation. Record observed, documented, inferred or unresolved per interaction. Verify high-impact unknowns before specifying their effects. |
| 2 | Report URLs, Pydantic imports, checksums, evidence links, CSV and workbook code | Split report dispatch, request state and query services. Replace the separate implementations of filtering and pagination with shared behavior. |
| 3 | Crawl jobs, audit evidence, review history, comparison, Google clients | Rebuild summaries and connectors around source selection. Replace links to legacy setup, run and evidence pages in each delivered workflow. |
| 4 | Persian normalization, catalog filters, lists, tags, campaign memberships and dated observations | Accept GSC terms with evidence and explicit tracking scope. Keep average positions out of actual rank history. Finish modes and campaign landscape. |
| 4A | Sherlock launcher, isolated paths, Projects, sidebar and switcher | Keep the shell independent. Shared host still registers legacy routes. Only retire each dependency after its native replacement passes. |

## Delivery order and release gates

Stage numbers describe dependencies. Each stage ships a working path from input to decision, including drill-down, return and export where applicable. Later reports can populate earlier dashboard cards without delaying the earlier release.

| Stage | Build and reuse | Required data and exit check |
| --- | --- | --- |
| 4B1 | Correct the shared traffic read path first. Deliver the outer toolkit rail and inner SEO menu, project setup, source selection and a GSC-only Dashboard trend and Pages table using saved imports. Extract the report context and table controls in that slice. | Stable IDs, source manifests, daily property baseline and separate page rows. Reproduce and close the [traffic findings](owned-search.md#offline-evidence). Two projects, property switch, missing days, reload and scoped CSV must agree. |
| 4B2 | Native Connections and Organic Traffic Insights. Add read-only GSC first, then optional GA4. Allow GSC queries to seed discovery. Follow a decline from chart to page to query, save selected queries and open a campaign. | Daily sync and backfill, pinned versions, comparable windows, explicit page matching. Run the owned-search journey below with GSC alone and both sources. Compare a small authorized sample to provider UI when connected. |
| 4B3 | Complete the native audit journey. Build the Site Audit project list first, then setup, queue, status, cancel/retry, issues, themes, affected pages, dated evidence, review and comparison. Reuse crawl, checks, indexed URL inspection and performance services. | Two sites, mixed depths, redirects, canonical conflicts, interrupted and capped runs. A page outside the second crawl is unassessed. Preserve review identity and show crawl time next to Google observation date. |
| 4B4 | Complete Keyword Overview, both Magic experiences, Saved Keywords and Position Tracking. Reuse catalogs, bundles and membership history. Add SEO → Extras → Search Discovery, native import, bulk selection, local tabs, trend and dated SERP drill-down. | Replay a three-level related-search graph, resolve ambiguous candidates, recover shared parents, stop cycles and verify cross-seed evidence, inline exports and source filters. Exercise the keyword journey with Persian variants, two markets, duplicate submission, fallback and missing dates. A saved GSC term with no capture stays unmeasured. All 4B workflows must now stay in Sherlock. |
| 5 | Domain Overview, Organic Rankings and its variants, Top Pages, Compare Domains and Keyword Gap. Reuse research/intelligence.py and observation bundles. Enable dashboard and keyword competitor links as readers become available. | Index comparable captures by corpus, date, engine, locale, device, measured depth and target rules. Reconcile intersections and distinct keywords by hand. Pass the competitor journey here. |
| 6 | Backlink Analytics, Referring Domains, Backlink Gap, Backlink Audit and Link Building. Reuse crawl links, imports and review tasks. | Source and destination URLs, anchors, attributes, domain grouping, dated retrieval and provenance. Reconcile edge and domain counts separately. Owned outbound links do not establish a competitor inbound graph. Incomplete recrawls cannot prove loss. |
| 7 | Strategy Builder, Topic Research, Content Template, Writing Assistant and On Page SEO Checker. Reuse Search Discovery evidence, clusters, question trees, brief sources, page checks, WordPress reader and tasks. | Trace a query cluster to a target page, editor version, recommendation, rerun and post-change comparison. Test Persian and English. Require explicit action for publishing. |
| 8 | AI Sources Overview, Sensor, Domain Rank, SEOquake boundary and offline release rehearsal. Finish cross-report navigation, source-page saved views and scheduled local exports on supported reports. | Separate answer/citation evidence from Google performance. Freeze panel and formulas before comparisons. Replay every supported contract with sources disconnected. Publish unresolved behavior and remove remaining workbench UI dependencies from Sherlock. |
| 9 | Validate targeted, analyst-initiated collection on the local host last. Reuse the fixture format. | Validate allowed sources, duplicate delivery, outages, locale, depth, freshness and fallback against dated manual samples. No recurring discovery by default. Retain local replay. |

### Discovery extension gate

In 4B4 select a seed, inspect related searches, keep relevant branches and follow them deeper. Show why an idea matched, retain every parent and let the analyst remove a branch. Save terms, return to the same scope and export the visible selection from the report. Replay without a network connection and distinguish uncollected branches from observed empty blocks. This is an additional Sherlock workflow outside the three frozen journeys.

### Journey gates

| Gate | Journey | Pass condition |
| --- | --- | --- |
| 4B2 | Additional owned-search journey | Select a finalized window and comparison, open losing pages, inspect a query trend, check GA4 context if present, save terms and transfer to a scoped campaign. Back restores the exact rows. Export identifies both periods, sources and any suppressed values. |
| 4B3 | Atlas audit journey | Dashboard → Site Audit → affected URL → review → rerun. Inspect evidence and distinguish fixed, persistent, new and unassessed. |
| 4B4 | Atlas keyword journey | Keyword → saved list → campaign → dated SERP. Preserve two organic positions for the same host and keep features separate. |
| 5 | Atlas competitor journey | Domain → Keyword Gap → competing page. Use the same corpus and depth on both sides, preserve filters on return and disclose missing crawl evidence. |

The previous plan required all three atlas journeys in 4B, although Domain Overview and Keyword Gap first ship in 5. Keep the full journey replay in 8. Do not block 4B on unavailable competitor data.

## Interface specification

Use atlas geometry and information order for each captured state. Keep the familiar report names, groups, local tabs, defaults and routes between reports. Use the product's own assets. Semrush is primary. Where the archive has gaps, use documented workflows and record the evidence grade. The [Semrush manual](https://www.semrush.com/knowledge-base/en/articles/18179588-organic-traffic-insights-manual) informs the landing-page drill-down, filters, tracking transfer and exports. [Ahrefs GSC reporting](https://help.ahrefs.com/en/articles/5311821-how-do-i-see-my-google-search-console-performance-in-ahrefs) informs period filters and opportunity exploration.

1. **Entry.** Persistent toolkit navigation, collapsible groups, active item visible, recent projects and a domain, URL or keyword search with explicit mode. Ad hoc research accepts a target without creating a project. Ask for project context when saving, connecting or tracking. A project switch clears incompatible IDs. Never silently substitute the first project.
2. **Scope.** Above the local tabs show target mode, market, device, dates and comparison as applicable. Separate project properties from research databases. An unavailable filter explains which source would enable it. Pin scope in the URL or an opaque saved-view ID. Do not put credentials or sensitive query strings into shareable links.
3. **Overview.** Prioritize date, current value, delta, trend and drill-down. Every tile opens its own filtered evidence with the same date and source. Dashboard 40 uses separate owned traffic, audit, campaign, competitive, link and AI panels. Show a compact setup action for missing data. Never fill a competitive tile from GSC.
4. **Investigation.** Reuse a trend chart, sortable and resizable table, column chooser, segments, visible filter chips, search, pagination, row expansion and evidence panel. Show selection count and distinguish page selection from all filtered rows. Stable sort includes a unique tie-break. Show Export on its source table or report. Follow the captured formats and placement. CSV and XLSX use the exact pinned filter, order and columns. Expose units and methodology beside metrics.
5. **Return.** Restore tab, filters, sorting, page, scroll, focused row and compatible selection after a drill-down. A refreshed dataset offers an explicit switch. Save views per project. Confirm transfers with counts for added, skipped and conflicting records.
6. **Recovery and access.** Specify loading, first use, permission lost, empty, stale, partial, failed and unsupported states. Keep the last good snapshot visible with its timestamp. Keyboard focus, chart text equivalents, readable contrast, bidi isolation for Persian queries and LTR URLs, zoom and mobile table overflow are release checks.

### Interaction gates

The stage is the first place to exercise the shared contract. Repeat the check on each applicable report. For unresolved controls the gate requires an evidence log only.

| Contract IDs | Stage | Acceptance example |
| --- | --- | --- |
| open-workspace,change-scope,project | 4B1 | Switch properties and navigate Back without leaking another project's selections. |
| filter,paginate,select,columns,export | 4B1 | Sort tied rows, change columns, select across pages and compare the export to the independent filtered IDs. |
| detail,access,preferences,local-ui | 4B1 | Open a metric, cancel a settings change and dismiss a panel without changing observations. An unavailable metric explains why. |
| import,refresh,inspect-control | 4B1 | Repeat an import, interrupt a refresh and confirm the prior version and unresolved control log remain intact. |
| copy,saved-list,transfer,campaign | 4B2 | Copy and save selected GSC queries. Choosing a destination cannot start collection. Repeating a transfer cannot duplicate membership. |
| audit-open,affected-url,finding,rerun | 4B3 | Preserve the selected audit, evidence and review state through a second crawl. |
| serp | 4B4 | Show dated organic slots separately from paid and feature placements. |
| gap,competing-page | 5 | Return to the exact competitor set after inspecting a rival page. |
| link-review | 6 | Keep one decision per prospect through repeated observations. |
| editor | 7 | Recover the last saved revision and its evidence after closing the editor. |

### Screen ownership

Each atlas family has a primary acceptance stage. Use its captured columns, zones and control bindings from inventory.js alongside the following additions. A dash means no captured body. For those four, get a documented or manual witness before claiming visual parity.

| Atlas family | Screens | Stage | Required behavior |
| --- | --- | --- | --- |
| projects | 43 | 4B1 | Portfolio cards, create and switch, GSC setup and independent metric freshness and retry states. Share is observed only. Do not infer external sharing. |
| family0 | 40 | 4B1 | Dashboard trend and scoped card drill-down. Add each later card when its owning stage passes. |
| family26 | - | 4B2 | Organic Traffic Insights page table, GSC query expansion, GA4 context, campaign transfer. |
| family1 | 42 | 4B3 | Site Audit project table with last update, coverage, health methodology and issue links, then audit detail. |
| family9 | 22,23 | 4B4 | Single and bulk lookup, regional coverage, features and SERP evidence. |
| family10 | 17,18,19 | 4B4 | All, broad and exact match states with explicit grouping and exclusions. |
| family11 | 20,21 | 4B4 | Bulk and topics states, selection across groups. |
| family13 | 26 | 4B4 | Lists, tags, evidence, duplicate handling and transfer. |
| family2 | 41 | 4B4 | Landscape by campaign, date, competitor and device. Distinguish missing checks and out-of-depth results. |
| family3 | 3 | 5 | Domain, subdomain, prefix and exact URL modes with clear sample coverage. |
| family4 | 5,6,7 | 5 | Overview, positions and competitors share one snapshot and scope. |
| family24 | - | 5 | Validate Organic Rankings 2.0 differences before building a second presentation. |
| family5 | 8 | 5 | Unique ranking queries per page and dated keyword detail. |
| family6 | 2 | 5 | Matched target comparison and history. |
| family7 | 4 | 5 | Shared, unique, missing and weaker terms under common observation coverage. |
| family18 | 30,31,32,33,34,35,36,37 | 6 | Entry, overview, all and best presets, anchors, bulk, network and outbound views. Verify captured preset parameters. |
| family19 | 38 | 6 | Referring domain to individual source links. |
| family8 | 1 | 6 | Target overlap by referring domain and actionable prospects. |
| family20 | 27,28,29 | 6 | Setup, overview, audit, evidence and review disposition. No automatic disavow. |
| family27 | - | 6 | Link Building prospect pipeline, manual outreach state and history. |
| family12 | 24,25 | 7 | Strategy table and page map share cluster membership. |
| family14 | 12,13 | 7 | Topic entry, results and brief selection. |
| family15 | 9 | 7 | Trace recommendations to the selected SERP and competitor text. |
| family16 | 10,11 | 7 | Entry and editor, autosave, version comparison and explainable checks. |
| family21 | 14 | 7 | Prioritized page and keyword ideas with evidence and recheck. |
| family17 | 39 | 8 | AI Sources Overview uses answers, platforms, prompts, citations and mention counts. |
| family22 | 16 | 8 | Sensor trends on a stable panel with sample size. |
| family23 | 15 | 8 | Regional domain ranking and movers with a named local formula. |
| family25 | - | 8 | Confirm external extension handoff and supported local equivalents. |

## Architecture boundaries

Keep a modular Python application and SQLite until measured workloads justify a different store. Build the first complete report before generalizing widgets. Keep collectors independent of FastAPI and HTML.

- **Shell and report registry.** Sherlock owns routes, templates and navigation. Map family, scope, tabs, required datasets, actions and evidence status once. Replace the parallel headings in studio.py and seo_reports.py. Move run and source handlers from server.py into shared application services. Keep DS frozen.
- **Report context.** Validate project and target IDs, ad hoc scope, filters, periods, market, language, device, source versions, sorting, selected rows and return context on every request. One report query serves cards, charts, table, details and exports. Pin row selection to its snapshot. Isolate per-user presentation settings from measurement data.
- **Identity and storage.** Split Sherlock migrations before changing shared tables. Existing project names and paths remain bridge keys only. Use immutable project, target, connection, campaign and dataset IDs, scoped foreign keys and reversible display-name changes. Preserve raw artifacts privately with checksums, source rows and retention controls. Keep a normalized index that can be rebuilt offline. Test fresh initialization, replay, rollback, deletion, reconnect and restart. No legacy data migration required.
- **Jobs.** Wrap ToolRunner and history in a durable queue with checkpoints, single-writer publication, cancel/retry, quotas and structured errors. Publish only validated snapshots atomically. Keep failed attempts visible. Drive CLI, UI and local collection through the same contracts.
- **Measurement families.** Owned performance, crawl evidence, SERP observations, keyword catalogs, backlink edges and AI answer samples have separate identities and denominators. Distinguish measured, imported, estimated and unavailable in UI and exports. Never call GSC impressions market volume or infer backlink authority from outbound crawl edges. Keep Brave and other providers optional and labeled by engine.

## Verification

Run the atlas verifier, the roadmap check and the offline traffic probe from the repository root with the development environment and src on PYTHONPATH. The probe reports current observations, not a pass verdict.

~~~powershell
$env:PYTHONPATH = (Resolve-Path src).Path
python docs/seo-workspace/verify.py
python docs/seo-workspace/check_roadmap.py
python docs/seo-workspace/probe_traffic.py
~~~

For each stage record fixture, viewport, expected and actual result, source, build and unresolved controls. Compare the original capture and Sherlock at the same viewport and zoom. Check desktop 1440 and 1280, mobile 390 and keyboard navigation at 200% zoom. Compare zone order, table density, visible actions, interaction outcomes and state recovery. Test with Persian and English sites, a new project, and a returning analyst. Ask a user to locate a decline, identify its source and save a query without coaching. Record wrong turns and failures before claiming usability.

Track separate denominators for menu destinations, captured states, verified actions, journey transitions, calculated metrics and data availability. Keep unresolved controls visible. A planned page earns navigation credit only. Run snapshot reconciliation and cross-project tests at every stage. Proposed performance budget on a recorded reference laptop with 100,000 facts is p95 under one second for a warm filtered table over 30 runs. Measure a cold start separately. Never scan every historical JSON file on a dashboard request.

## Phase 9 evidence

[Local rehearsal and capture protocol](PHASE_9.md) and [manual cases 22-26](TEST_LOG.md) cover the reviewed Google workflow. The regional release gate remains open until dated analyst samples confirm locale, accuracy, freshness and relevance on the intended host.

## Optional extensions after Phase 9

These are independent follow-ups. They do not block release or change the order of local collection validation.

1. **Intent-aware clustering.** Combine explicit intent labels and optional locally run multilingual embeddings with the existing SERP overlap graph. Preserve the observed edges and support reversible manual splits and merges. Compare against hand-labelled English and Persian pairs, including ambiguous queries. Report precision and recall by language before changing defaults.
2. **Persian readability.** Add sentence boundary detection, half-space and punctuation guidance, repeated-word checks and explainable style suggestions. Validate against native editor annotations. Measure false positives separately for headings, technical terms and mixed-script text.
3. **Similarity, originality and tone.** Compare passages against an authorized local reference corpus with source spans and exclusions for quotes. Evaluate tone against an explicit style guide. Distinguish matching text from a plagiarism judgment. Offer broader checks only through a verified opt-in provider with disclosed coverage, cost and data transfer.
4. **WordPress and real references.** Rehearse the existing reader and competitor-text joins on a permitted staging site. Add field mapping diagnostics and stale-reference warnings where needed. Compare URLs, revision dates and excerpts by hand. Keep absent or truncated evidence unassessed.
5. **Optional publishing workflow.** Start with a staging draft and a preview diff. Bind explicit approval to site, page, revision and intended status. Reject stale revisions, prevent duplicate submissions, record the returned revision and test rollback. Any unattended publishing requires a separate product decision and remains off by default.
