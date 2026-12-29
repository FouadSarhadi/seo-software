# Owned search | design and verification for 4B

[Roadmap](roadmap.md) · Review baseline SR `d32517c` · 12 December 2026

Use Search Console (GSC) for organic search visibility on authorized properties. Google Analytics 4 (GA4) adds landing sessions, engagement and business outcomes. The crawl explains what the page currently exposes. A dated SERP capture shows observed rankings in a particular market. Keep all four time axes visible. Follow [Google's comparison guidance](https://developers.google.com/search/docs/monitor-debug/google-analytics-search-console).

## Offline evidence

The [probe](probe_traffic.py) seeds a temporary SQLite workspace and exercises the actual Sherlock routes and supporting workbench reader. It needs no network, secrets or user database. The independent calculation uses SQL over the input rows. These are **open defects and acceptance criteria**, not production fixes.

| Case | Observed on SR | Required outcome |
| --- | --- | --- |
| 99 impressions at 2 and 1 at 40, compatible page-detail rows | Supporting traffic page displays 21.0. SQL returns 2.38. CTR agrees at 10%. | Use the provider value at native grain. For compatible rollups use impression weights and round at display only. Detail still does not represent the property total. |
| Project with no datasets, two others with GSC imports | Supporting page says GSC data retrieved, citing another project's date. | Scope every source list, status, action, artifact and export to the project and binding. Keep manual import separate from successful API retrieval. |
| A row with missing clicks | Sherlock displays 0 clicks. | Unknown is unavailable, true zero stays zero. Mixed completeness requires a labeled subtotal and coverage. |
| Oct 1 GSC and Oct 5 unfiltered GA4 | Sherlock shows the two dated cards together. No indication of the channel or incompatibility. | Allow clearly labeled independent cards. Disable joined rows and cross-source comparisons until the scopes qualify. |
| Unknown explicit GSC source | Dashboard returns 200 with fallback. Traffic Insights returns 404. | Reject an unknown or out-of-scope explicit reference everywhere. Only choose a default when no reference was requested. |

The existing test `test_ui_search_traffic_shows_totals_trend_and_rankings` encodes the unweighted result 4.7. Its own rows give (100 × 3.5 + 50 × 6.5 + 50 × 4) / 200 = 4.375. When implementing, create regression assertions in the new reader, replace the obsolete expectation where the reader is shared and flag legacy-only behavior. Preserve the original DS snapshot. Add a null metric control, a real zero, an absent query, repeated pulls, two properties with the same path and two dates spanning a daylight-saving transition.

## Source and script changes

All paths below are relative to src/seo_analysis. Keep the project a local modular application. The following are proposed interfaces and changes.

| Current owner | Finding and action |
| --- | --- |
| connectors/google.py, storage/history.py, storage/removal.py | Keep read-only OAuth, OS keyring, locking and property chooser. Key already includes resolved data path, project name and service. Move to immutable workspace and connection IDs. Current project/service primary key allows one choice per provider. Version bindings for target, property and optional stream. Preserve history across property switches. Test rename, reconnect, revoke, deletion and restart. |
| connectors/search_console.py, connectors/gsc.py, research/imports.py | Current API validator and general CSV import require query or page. Neither can ingest a native date-only property baseline. Add typed requests and import profiles for totals, pages, queries and pairs. Consolidate the older CSV/API path behind the same adapter. Its dictionary loaders overwrite repeated page or query-page keys. Never drop dimension columns before checking grain. |
| connectors/ga4.py, cli_integrations.py | Keep ordered pagination, header checks, optional stream, response metadata and quota handling. Add a date dimension, session source/medium filters, metric selection and property timezone. Update request validation and decoder together. Current decoder expects one dimension and collapses duplicate paths. Key by the entire tuple. Expose stream and filters consistently in Sherlock, CLI and saved jobs. |
| ui/server.py, ui/seo_reports.py, ui/traffic_insights.html, ui/audit_workspace.html | Extract one owned-performance service from traffic_datasets, traffic_for_project, gsc_summary, ga4_summary, compare_periods and page_detail. Presently the reader drops most metadata, opens many JSON files and picks latest sources independently. Page detail can sum overlapping runs. Select a snapshot per provider and grain first. Pass both IDs through links. Replace fixed top 10 pages and 100 query rows with paged results and filtered export. |
| core/urls.py, reporting/workbook.py, analysis/analyze.py | Reuse url_key and workbook evidence states. Centralize URL matching. Remove implicit crawl-origin assumptions for imported GA4 paths. Route workbook, similarity, cannibalization and affected-page analysis through the same match decisions. |
| research/content_plan.py, research/intelligence.py | Keep non-overlap, finalized-period and sample guards. Replace assumptions about absent dimensions with explicit grain. Feed the same qualified comparisons into content decay, briefing and task prioritization. Keep GSC terms separate from observed competitor sets. |
| ui/keyword_routes.py, storage/keyword_store.py, research/keyword_views.py | Current catalogs select keyword imports, not GSC. Add a separate owned-query source, retain all source references for collapsed variants and create idempotent transfers to lists and campaigns. Ask for target market if unavailable. Never put GSC impressions in volume or decimal position in a SERP slot. |
| app/runner.py, app/operations.py, ui/studio.py | Separate request, fetch, normalize, validate, publish and report steps. Use a common job and query service from Sherlock and scripts. Replace in-memory-only progress with durable checkpoints for backfills. Keep credentials in the host credential store and private data in the local workspace. |

## Smallest useful data model

Keep versioned normalized artifacts and SQLite indexes. Add Sherlock-owned migrations before new facts. Do not prebuild a warehouse. Start with these logical records and name fields consistently across scripts.

- **Binding** links a stable project and target to provider, property, stream, confirmed host scope, credential reference, validity interval and timezone. Distinguish GSC domain and URL-prefix properties. A property covering many hosts is not automatically identical to the audited target. Display the actual scope. Do not attach private data to arbitrary domain searches.
- **Request and run** capture binding revision, inclusive dates, provider-local timezone, dimensions, filters, search type and scope or channel, requested aggregation, freshness and schema. Hash normalized request fields. Keep each attempt, timestamp, response warnings, observed aggregation, quotas, row count, cutoff, hashes and validation result. Metric support is explicit per request.
- **Partition** identifies a provider-local day and compatible request shape. Distinguish provider coverage from transport completion. Store source row IDs and page/cursor offsets. A validated revision replaces the active revision atomically. A failed, truncated or provisional retry cannot displace a good final version. Preserve period-only imports as indivisible windows. Never concatenate overlapping aggregates.
- **Facts** store daily GSC property, page, query and query-page data as distinct grains and GA4 day × landing path × selected session scope separately. Include the complete dimension tuple and partition revision in uniqueness. Keep numeric nulls, original text, provider country, raw URL, normalized keys and evidence. Index selected binding, grain and day, then page or query as needed. Rebuild from artifacts and verify row counts and checksums.
- **Report snapshot** pins partition revisions, coverage, matching policy, metric definitions, filters and selected comparison. Chart, detail, saved view, export and rerun must reference that snapshot. An expired or deleted source is unavailable. Retention and deletion cover indexes, caches and artifacts as well as credentials. Scrub sensitive URL parameters from logs and shared exports.

## GSC collection and measurement

[Daily extraction guidance](https://developers.google.com/webmaster-tools/v1/how-tos/all-your-data) · [Request reference](https://developers.google.com/webmaster-tools/v1/searchanalytics/query) · [Position definition](https://support.google.com/webmasters/answer/7042828?hl=en) · [Quotas](https://developers.google.com/webmaster-tools/limits)

1. Verify the selected property and permissions, discover available finalized dates and show the latest day. Start with a proposed 28 complete days versus the preceding 28. Fetch daily web totals first. Queue page and query detail for the same windows, then optional longer history. Make incomplete coverage visible immediately. Refresh recently changed partitions and allow explicit reprocessing. Provisional data is a separate opt-in view.
2. Use the following independent request profiles. Always record actual response aggregation. A filter may require a different aggregation. Never combine totals with their own breakdowns.

| Profile | Dimensions and scope | Use |
| --- | --- | --- |
| Property trend | date, byProperty for supported unfiltered web reporting | Headline clicks, impressions, CTR and position. Use a fresh provider aggregate for a new supported filter. |
| Pages | date and page, byPage | Landing opportunities, crawl, index and content context. |
| Queries | date and query, property aggregation when allowed | Query trends, brand segments and saved terms. |
| Page queries | date, page and query, byPage, targeted where practical | Drill-down and competing owned URLs. Suppressed queries remain missing. Never manufacture pairs by joining independent lists. |
| Segments | Country or device filters at the required grain, separate request for supported search appearance | Use provider-specific dimensions. Map GSC three-letter countries to internal two-letter codes, e.g. IRN to IR, preserving raw values. Searcher country is neither content language nor the campaign's default market. |

3. Keep pagination bounded with explicit stop reasons. The current 50,000 local maximum applies to a whole request interval. Google's exposure ceiling is per day per search type. Daily partitions reduce avoidable loss. A successful last page does not guarantee all queries were exposed. Do not add device or country breakdowns to totals. Handle rate limits with bounded backoff, resume checkpoints and separate URL Inspection quotas. Keep a future [bulk export adapter](https://support.google.com/webmasters/answer/12917174?hl=en) optional. Its position sums use a zero-based convention unlike the API average.
4. CTR = sum(clicks) / sum(impressions) over compatible complete operands. Store fractions, display percentages. For valid disjoint rows, position = sum(position × impressions) / sum(impressions). Missing required weights or zero denominator means unavailable. Compare CTR in percentage points and define position improvement as previous minus current. Suppressed or absent rows do not establish lost rankings. Show first or last observed and disclose sample limits.
5. Extend search types through a capability matrix. Check eligibility for branded classification and [Google generative AI performance](https://developers.google.com/search/blog/2026/12/search-console-api-ai-platforms). The documented generativeAi scope is a subset, lacks average position and must not be added to the overall total. It provides owned performance, never the independent prompt and citation evidence required by screen 39.

## GA4 and page identity

Use the [GA4 schema](https://developers.google.com/analytics/devguides/reporting/data/v1/api-schema), [compatibility method](https://developers.google.com/analytics/devguides/reporting/data/v1/rest/v1beta/properties/checkCompatibility) and [response metadata](https://developers.google.com/analytics/devguides/reporting/data/v1/rest/v1beta/ResponseMetaData).

- Default the Google comparison to web sessions with sessionSource = google and sessionMedium = organic. Provide clearly separate all-organic and all-channel views. Save the exact filter and stream. Check dimension and metric compatibility on the connected property before enabling a preset. Keep property totals separate from segmented rows. Never sum distinct users across pages or days.
- Begin with sessions and key events. Add engaged sessions and session key event rate when supported. Key event counts may include multiple events per session. Do not derive a conversion probability by dividing event count by sessions. Keep the existing conversions field as an explicit input alias. Preserve sampling, threshold, other-row, schema restriction and timezone metadata through export.
- The GA4 landing field supplies a path and query string. Require a confirmed origin or verified single-host mapping before constructing an absolute URL. Stream alone does not prove host. Keep unknown, ambiguous, unmatched, outside-scope, redirected, declared canonical and Google-selected canonical distinct. Default to strict matches. Keep campaign parameters, fragments and normalization decisions auditable. Test Persian encoded slugs, Unicode hosts, slash variants and content-bearing query strings.
- Aggregate each source independently to one row per comparable page and window before aligning. Show unmatched rows and match coverage. Two GSC queries and 12 GA4 sessions on one page must still show 12 sessions. Show no session or key event attribution per query. GSC uses Pacific dates and GA4 uses property dates. With different zones show clearly labeled parallel series. Never shift daily aggregates to simulate exact hourly alignment.
- A GA4-only setup supports landing engagement without query visibility. A GSC-only setup supports discovery and tracking transfer without GA4. Disconnected, expired, insufficient permission, pending, partial, stale and successful are different states. Retain read-only access to permitted local history and explain how to remove it.

## Analyst decisions and acceptance

| Analyst question | Evidence and next action | Guard |
| --- | --- | --- |
| Why did clicks fall? | Page and query deltas, device and country breakdown, impressions and CTR. Open audit changes and annotate releases. | Compare equal complete windows and weekdays. Keep seasonality and site changes visible. Avoid causal claims. |
| Which pages should we improve? | Rank by observed click decline and exposure. Offer a CTR opportunity estimate against the site's comparable position, brand and device cohorts. Link to titles, snippets and tasks. | Require adequate support, show sample size, baseline and uncertainty. Label estimates. Avoid universal CTR curves or arbitrary authority scores. |
| Are two pages competing? | Track the same query across URLs and repeated switches in leading URL, review canonical and intent evidence, then open a review task. | Multiple URLs alone are a candidate signal. Avoid automatic consolidation recommendations. |
| Did a change help? | Record change date, affected URLs, before and after windows, comparable unchanged pages if available, then rerun crawl and review search and landing trends. | Separate technical resolution, observed movement and causal confidence. Include indexing lag and visibility gaps. |

Run fixture suites first. Before trusting real traffic, reconcile one small finalized property interval, one page and one query against matching GSC reports, and a landing page against a GA4 report with the same session scope. Save request fingerprints and explain differences in rounding, thresholds, freshness and missing queries. Repeat after reconnecting a different property. Never reconcile GSC clicks directly to GA4 session counts.
