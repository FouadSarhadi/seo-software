# Sherlock developer regression log

## SR2 · Business relevance, publishers and retained history

- 68 focused tests passed including project isolation, feedback removal, publisher export, shared-page recovery, leap-year range limits and a simulated 731-day request across four profiles. A forced refresh reused eight saved records after the simulated Google window moved, with no new calls. No live backfill.
- Desktop Edge at 1440 × 900 opened Connections, Collect keywords, Content & publisher research and Public data without document overflow on empty fixtures.
- Read-only Persian project check on 2,448 saved query rows (28 Nov–25 Dec 2026). The seed اتوماسیون اداری went from 113 direct candidates to 188 including 75 tentative matches. Five requested phrases held positions 1, 3, 7, 10 and 11. No claim of improved precision.
- Public heading samples from King Arthur Baking, Lonely Planet and Python.org yielded baking, travel and software development. For bread and python each live probe returned 20 news items, 12 books, 15 community questions, 15 Crossref works and 12 monthly article observations. For travel the latter three returned data while news and books were unavailable. Samples test retrieval and rough topic fit only.
- Google Books returned 403. GDELT, Wayback CDX and Common Crawl URL probes timed out. These probes do not count as working integrations. See [owner review](SR2_OWNER_REVIEW.md).

## Topic relevance and saved Google paths

Desktop Edge validated a 21-field form with every option selected and blank language and country. Exercise the POST with all feeds and switches, then save two linked Google captures with a return edge. Confirm replay yields two distinct child phrases and the observed host. Check ranking overrides, zero clicks, exports, landing evidence and earlier collection compatibility. Read-only evaluation on the prior Persian report and a fresh combined run placed all five requested product examples within the first eleven. This is a targeted check, not a general accuracy estimate. The unpacked extension click path still needs a real user browser check.

## SR2 • Desktop automated keyword collection

48 focused tests passed. Verified cycle suppression, provider family grouping, exact site matches, isolation of local phrases, UTF-16 query exports, Excel and CSV downloads, saved replay and Keyword Magic handoff. Type checks and Ruff passed during development. Checked the provider sections at 1440 px in Edge. No mobile run.

A live English flow in a disposable project returned 119 rows. The workbook contained 120 rows including its header. Keyword Magic opened successfully. The Persian trial ran six distinct lookups without a country hint. Independently summed daily clicks for exact matches and impressions for the displayed local-only sample against the saved report. No account refresh or site changes. Counts fluctuate. Keep private keywords and traffic outside Git.

## SR2 • Data providers

45 focused tests passed across provider imports, keyword research and forecast checks. Fixtures cover domain rejection before requests, partial service failure, DNS deduplication, cross-project isolation, saved snapshot replay, Persian query text, duplicates, impossible counts, sparse impressions and reference-only terms. Edge rendered all four sections at 390 and 1440 pixels without document overflow.

Live public probes used example.com and generic English and Persian seeds. Status returned 12 entries, Wayback one capture and DNS two record-type results. Google autocomplete returned nine suggestions per seed. Wikidata returned nine English and ten Persian candidates. Stack Exchange returned 13 English and zero Persian titles. Counts vary. Tranco returned 404 and remains unconnected. No customer site, paid credential or private export was used.

## SR2 • Store-sized page budgets and AI crawler visibility

Two local tests initially failed when the page count was omitted. Restoring the 100-page default resolved both. All nine audit intelligence tests passed on rerun. Commit `3d2f2ba` passed [all six GitHub checks](https://github.com/FouadSarhadi/seo-software/actions/runs/52781169505), covering code quality, Studio browser workflows and Python 3.12 and 3.13 on Windows and Ubuntu.

Local fixtures fetched the homepage and all 520 product pages exactly once per product. The final product showed all seven crawler decisions with GPTBot blocked and OAI-SearchBot allowed even with the optional llms.txt probe disabled. A separate discovery test queued 12,000 products plus the homepage without fetching product pages. The settings form accepted 50,000, rejected zero and displayed automatic checks. A migration test preserved a saved 500-page workflow and updated it to 50,000. Explicit request and time budgets still override automatic sizing. Both guides validated. No live site requests.


## SR2 • Site Audit prioritization, coverage and scoring

Commit `e4f6d9e` passed [all six GitHub checks](https://github.com/FouadSarhadi/seo-software/actions/runs/52773422317), covering code quality, Studio browser workflows and Python 3.12 and 3.13 on Windows and Ubuntu.

Run the workspace check.py with tests/test_audit_intelligence.py, tests/test_sr2_site_audit.py, tests/test_studio_audit.py, tests/test_discovery.py, tests/test_history.py and tests/test_studio_entry.py. All 32 passed locally with one Starlette deprecation warning. Both generated guides passed validation. Practice journeys passed at desktop and phone widths.

Local fixtures cover repeated layouts and filtered exports, commercial and GSC ranking, off-map discovery with a fixed page budget, possible orphans, website fallback without a sitemap, offline browser changes to title and H1, skipped scripts, distinct technical and traffic-weighted scores, complete and sparse weekly observations and refreshed GSC imports. No live site changes or new Google sync. Historical click comparisons validate the calculation only. Cross-project calibration still needs longitudinal evidence.


## SR2 • Live website audit verification • 2026-12-30

- Compared a first-come 100-URL sample with a website run prioritizing clicked sitemap URLs. Checked the full sitemap index separately. All 224 unique entries from two child maps were observed. A separate XML parser confirmed exact set equality.
- Independently fetched a sample and all flagged heading, description and redirect cases. Checked canonical destinations, script URLs, robots directives and the optional guide. Verified both initial and final responses. Findings reflect server HTML. Browser execution and live CMS changes are outside this run.
- Recomputed daily page totals using SQL on the saved 56-day GSC Web snapshot. Matched each of 224 page and 316 finding export rows by exact URL, including zero, missing, canonical and redirect cases. Keep exports and site-specific traffic outside Git.
- Regression command: python -m pytest -q tests/test_sr2_site_audit.py tests/test_studio_audit.py tests/test_history.py tests/test_discovery.py tests/test_studio_entry.py. All 26 passed. Synthetic coverage includes a busy posts map, a second child map, stale GSC URLs, template-heavy pages, redirect status and distinct canonical clicks.

## SR2 • Site Audit

Run tests/test_sr2_site_audit.py with tests/test_studio_audit.py and tests/test_dashboard.py. The local five-URL fixture checks two 404s, two distinct incoming links, seven crawler policies, optional llms.txt, 40% local health and readiness, missing history, Search Console exact matches, exports, tasks and reversible exclusions. Run rehearse.py --practice to exercise both viewport sizes from Keyword Magic through the sample crawl, repair panel, selected export, title fix and Dashboard. Owner checks are in SR2_OWNER_REVIEW.md.

Local verification on 2026-12-30. Both practice widths, the 120-screen browser review, guide validation, Ruff, mypy and Bandit passed. The full suite returned 399 passes, two optional skips (Hazm and standalone Chromium) and a project pagination regression. Moved the settings gear to Set up and reran all 13 Studio entry and audit tests successfully.

## SR2 • Keyword Magic • regular workspace and suggestions

- Run check.py with tests/test_magic_research.py plus the focused set in the original SR2 entry. Include --pilot. Use rehearse.py --practice for the desktop and phone flows. The browser intercepts suggestion requests with a deterministic local response. The parser fixture also covers 32 Persian questions, 31 searches, ads and a challenge page.
- Exercise exact measurement joins, unknown values, inferred intent, GSC scope, wrong-project rejection, previous captures, monthly trends, partial provider failure and free account guards. Run the full checkpoint before closing this batch.
- Independent local check on 2026-12-30. A separate SQL calculation matched all 687 eligible click gaps among 2,448 saved queries. A disposable workspace used the existing snapshot and a single public Persian seed. Bing returned 11 suggestions, DuckDuckGo 7, Yahoo 10 and Qwant 6. The report kept 24 unique rows including the seed before and after attaching GSC. Provider responses will vary. No site history was sent to public sources.
- See [owner review](SR2_OWNER_REVIEW.md). Real Google markup and account-specific exports remain optional operator checks. Scores stay unchanged pending manual comparison.
- All 120 responsive screens passed in Edge. Fixed the overlapping Reset filters hit area and updated Broad Match and Exact Match label checks. Cross-format reconciliation of the same downloads passed with empty Excel cells compared to blank CSV fields. The first full run's sole failing practice startup check was fixed and rerun with the six new tests.

## SR2 regular-project Keyword Magic

Check the default metrics table and Site performance switch with --pilot. Practice exercises a synthetic Google event, project-domain citation, duplicate removal and import on desktop and phone. Include tests/test_topic_sources.py for partial service failure and deduplication. Live public checks in Persian and English verified source responses, not search demand. Real Google DOM accuracy remains an external check.


## SR2 tab 01 • Keyword Magic

See [screen map and one manual walkthrough](SR2_KEYWORD_MAGIC.md). Run check.py with tests/test_w3.py, tests/test_report_controls.py, tests/test_owned_keywords.py, tests/test_discovery.py, tests/test_local_capture.py, tests/test_studio_entry.py, tests/test_editorial.py and tests/test_keyword_workspace.py plus --pilot. Run rehearse.py --practice for the English and Persian paths. The olive oil fixture checks 5 rows, 116400 total, preview, first and repeated saves and Excel at 1340 and 390. Browser helper parser fixture runs with node tools/sherlock-google-test.cjs followed by the absolute Playwright driver/package directory. Live extension installation and Google markup are unverified. No private captures in CI. Review this tab before moving on.


## M3 existing pages and Strategy Builder

Based on 369393f. Repeat with the focused check below including tests/test_keyword_workspace.py and --pilot. 29 tests passed. Edge at 1440 and 390 exercised a synthetic Google refresh, keyword selection, saving, existing URL review, assigned filter, keyboard topic jump, Table return and prefilled brief. Tests cover exact Persian variants, English tie, override, partial and changed property rejection, isolation, parent and child links, move, merge, restore and filter persistence. Ruff, mypy and guide checks passed. The pilot is included in the next approved CI push.

Independently grouped a local saved report by raw query and exact URL in SQLite for its final 28 days. Compared both aggregated metrics for every pair in the property query set. No mismatches. No live sync or user project edits. See [visual scope and limits](OWNED_KEYWORDS.md). UI2 stays at 55 pending the rest of the workflow. A3 stays at 30 until representative prioritization is demonstrated. Product evidence remains 50.30 with 97 weight assessed. Keep the 63.41 historical estimate pending the broader screen review. No owner test due.


## M3 site queries to planning and tracking

Based on 614c119. The [site-query guide](OWNED_KEYWORDS.md) records the source semantics and independent offline SQL comparison. Run the compact check with tests/test_owned_keywords.py, tests/test_discovery.py, tests/test_local_capture.py, tests/test_studio_entry.py, tests/test_editorial.py, tests/test_keyword_workspace.py and tests/test_owned_workflow.py plus --pilot. All 34 tests passed with one existing TestClient warning. Ruff and mypy passed. The browser pilot checks the two-day example for 16 clicks and 80 impressions at 1440 and 390 pixels. J2 gains one weighted point. No reference layout score change.

Optional owner check within the existing walkthrough. From a saved Web report, explore one Persian seed, decide whether its evidence justifies a new page and open the plan. Note any unexpected group or missing source. This work requires no new consent or live refresh.

## M2 live Search Console and regional evidence

From d37611e on SR. [Live checks](GOOGLE_REFRESH.md) covered both reporting periods, URL and query filters, saved project scope, the Dashboard and Organic Traffic Insights. No property identifiers, actual metrics, raw data or OAuth settings are required by CI. No recurring refresh was enabled.

[Regional evidence](REGIONAL_SEARCH.md) adds a scoped second capture, history, retries and per-block dates. Run the compact check with tests/test_local_capture.py, tests/test_discovery.py, tests/test_studio_entry.py, tests/test_studio.py and tests/test_studio_providers.py plus --browser. The 25 tests passed with the existing TestClient warning. Ruff and mypy passed. The mobile sweep flagged wide observation labels in both Keyword Magic variants. After constraining the selectors, the full browser rerun passed 120 routes at four widths. The follow-up workflow retained three unique suggestions. The Dashboard and Keyword Magic exports matched the filtered rows.

Product evidence gains 1.20 points for D1 and 2.25 for D2. The 43-screen reference estimate stays unchanged. Real regional accuracy, GA4 consent and the owner's day-to-day experience remain open.

GitHub Actions on db4f180 caught two older Domain Overview assertions. Check the GB market meter with the filtered and unfiltered sample size, then the named competitor chart point and overlap. The header icon is outside the plot. All eight W4 tests passed locally after the correction.

## Sherlock upgrade on SR

From fd6a74f. Use Start Sherlock.bat for the existing workspace and Try Sherlock.bat for disposable examples. The previous launchers forward to their matching replacements. The Python distribution, imports, crawler identity, local data directories, stored workflow IDs and credential keys are stable. Keep the original directories in place.

The new and previous main launchers passed --check. The focused run covered test_sherlock_upgrade, test_studio, test_search_console, test_google_connections, test_ui, test_desktop, test_data_management, test_console and test_source_refresh. All 68 passed with one TestClient deprecation warning. Five pilot reports passed at 1440 and 390 pixels. Ruff and mypy passed. Both guides passed content and structure checks. The wheel includes both pairs of command names and the renamed interface.

The full synthetic browser run passed 30 routes at four widths and reconciled both sets of CSV and Excel exports. Practice passed at both widths. The Dashboard help check now verifies import and retry instructions plus the visible Sherlock name. The Windows build initially omitted the domain suffix list. The rebuilt Workbench bundles it and passed packaging/smoke_desktop.py on Windows, checking the Overview link and the form on /audit/new in a temporary workspace.

The live workspace path, projects, research defaults and Google bindings matched their pre-upgrade fingerprint. The saved read-only connection returned the same seven days and totals as the previous check. No sync or scheduled refresh was started. No credentials or live values are included in the test data. No change to the product or reference scores.

## M2 Google source refresh

From e29f665 on SR. Run `python docs/seo-workspace/check.py tests/test_source_refresh.py tests/test_insights.py tests/test_history.py tests/test_dashboard.py tests/test_owned_workflow.py --pilot`. The focused run passed 26 tests with one TestClient warning. The five-screen pilot used a simulated property on a temporary project at 1440 and 390 pixels. It tested sync and switching from manual to daily updates and back. Both guides were rebuilt and verified.

The simulated three-day retry reused 11 of 12 extracts. Missing property totals stayed partial. A mismatched cached scope forced a new read. Tested interruption, second-process exclusion, one catch-up window, cancellation, property changes and stale settings. A timing regression now forces the job to finish while the Dashboard reads its snapshot list and checks that the progress screen continues polling.

Separate live check on 29 December 2026. The saved URL-prefix property matched the project website. The app's read-only connector fetched seven final Web days with distinct dates and consistent daily CTR. No live credentials, site data, identifiers or totals are included in these fixtures. No live sync or recurring updates were started by the check. A full 56-day comparison remains part of the existing [owner review](OWNER_REVIEW.md). See [refresh behavior](GOOGLE_REFRESH.md).

## M1 five-screen release and search entry

From 95b832e on SR. [Visual review](M1_VISUAL_REVIEW.md) records the local archives, independent source checks and the two layout credits. The [owner guide](OWNER_REVIEW.md) still has just three optional tasks.

- Run `python docs/seo-workspace/check.py tests/test_studio_entry.py tests/test_studio.py tests/test_dashboard.py tests/test_studio_audit.py tests/test_insights.py tests/test_w3.py tests/test_competitive.py tests/test_keyword_workspace.py tests/test_discovery.py tests/test_atlas_acceptance.py --browser`. 38 tests passed with one TestClient warning. The browser rerun with 18 affected tests passed all 120 combinations of reports and widths with zero external requests. Both 55-row sets reconciled with filtered and selected exports. The previous run exposed an ambiguous Analyze button and a closed mobile group picker. The header has a unique accessible name and the group sorting link now reopens its panel.
- Run `python docs/seo-workspace/check.py --pilot` and `python docs/seo-workspace/rehearse.py --practice`. Verified website and keyword entry, project choice, mobile controls, matched growth, country coverage, audit filtering, date navigation, column sorting and the practice journeys. Four Dashboard trends show gaps, impression-weighted position and click-through rate. A lower numerical position plots higher. An incomplete comparison has no delta.
- Negative cases include unknown projects, invalid sites, a wrong market or language, missing metrics and malformed ranges. The controlled sample ranks on three of five searches but improves from zero to one on the single common search. An unknown CPC does not pass a zero maximum.
- Both guides regenerated and validated. Ruff, mypy and score arithmetic passed. No live Google access, regional acquisition, push or private captures in the repository.

## Project defaults and first Google connection

From 663ae45. Search Market and Language by English or Persian name or code on creation and in Dashboard research settings. Old project device values are ignored. Device remains explicit on individual captures. First sync suggests 56 days. Windows Copy as path quotes are accepted. Run `python docs/seo-workspace/check.py tests/test_dashboard.py tests/test_insights.py tests/test_local_capture.py tests/test_studio.py tests/test_discovery.py tests/test_w3.py --browser`. 23 tests and 120 route/width checks passed including keyboard and mouse locale selection at 390 and 1440. One TestClient deprecation warning. Guide validation, Ruff and mypy passed. Live OAuth and real numbers remain unverified. See [first connection](OWNER_REVIEW.md).

## M1 keyword research and repair verification with M2 observations

From `36b97d2` on SR. [Owner preview](OWNER_REVIEW.md) is optional. No extra owner checklist. The saved Keyword Magic All Keywords page shows group filters, keyword transfer and export. Saved Keywords shows list creation. The local Site Audit capture covers the project entry, not a populated verification result. See [Semrush Saved Keywords](https://www.semrush.com/knowledge-base/en/articles/18624221-saved-keywords) and [Site Audit reports](https://www.semrush.com/knowledge-base/en/articles/18180164-exporting-site-audit-results). Sherlock uses its own transparent priority ordering and explicit confirmation of local access.

- Run `python docs/seo-workspace/rehearse.py --practice` with the browser extra, Node and Edge installed. Both 1440 and 390 passed. Start in the banner, research the sample seed, check the question filter, save a new list, reload, add to brief and use Back to plan the list. Verify three distinct suggestions from five edges, including one loop and one duplicate. Volume stays unknown. The real search acquisition routes accept reviewed saved Google HTML or a search edge CSV. The controlled Persian test also checks wrong project, market, language, device, nonexistent rows, absent seed, duplicate list, dated tracking and source recovery.
- On both widths open the sample audit, follow the missing title to the affected page, run the simulated repair and actual recrawl, reload the comparison and return to the project Dashboard. On the regular server the fixture test changes the site externally, requires renewed permission for a local address and compares the same page and rule to the chosen earlier crawl. Check persistent and unassessed cases against the bounded crawl fixture. The sample button only edits the fictional site.
- Run `python docs/seo-workspace/check.py tests/test_dashboard.py tests/test_owned_workflow.py tests/test_insights.py tests/test_studio.py tests/test_local_capture.py tests/test_studio_providers.py tests/test_atlas_acceptance.py tests/test_studio_audit.py tests/test_keyword_workspace.py tests/test_editorial.py tests/test_discovery.py tests/test_content_plan.py tests/test_w3.py tests/test_w4.py tests/test_competitive.py --browser`. 72 focused tests passed with one Starlette TestClient deprecation warning. The 120 route and width checks passed with no external browser requests. Both 55-row CSV and Excel comparisons passed, as did Ruff and mypy. After hiding the practice repair button when the title is already fixed, the practice browser test and eight audit and evidence tests passed again. The separate five-screen pilot passed. Both Word files regenerated and checked. GitHub Actions now runs the practice rehearsal in addition to the shared Sherlock checks.
- Open evidence: real regional capture and repeat acquisition, representative site priorities, live GSC and owner feedback. The [coverage table](PRODUCT_COVERAGE.md) records A4, J2 and J3 changes. The five-screen visual comparison and Domain Overview transfer remain open. No private captures are sent to CI.

## M0 / M1 project preview with M2 Search Console

[Owner preview](OWNER_REVIEW.md) is optional. From base `866ad8a`, run `python docs/seo-workspace/check.py tests/test_dashboard.py tests/test_owned_workflow.py tests/test_insights.py tests/test_studio.py tests/test_local_capture.py tests/test_studio_providers.py tests/test_atlas_acceptance.py tests/test_studio_audit.py --pilot`. Local result: 37 passed, one TestClient deprecation warning. Five reports at 390 and 1440 passed. Ruff, mypy, launcher dependency check and both regenerated guide checks passed.

- In the shared browser run (`check.py --browser`), 120 route/width checks passed. The new project journey at both widths imports W2 (170 clicks, 1,800 impressions), follows the Persian loss and reopens a saved action. Clicks fall from 100 to 70. Cars lose 35 and bikes gain 5. The query loss of 24 is already included. Practice additions then passed the focused suite and pilot.
- The practice test starts a loopback server on a temporary port, opens keyword research, runs a two-page crawl, checks for a missing title, repairs and recrawls. The regular audit test covers affected URL inspection. Practice uses local data, never a live Google account.
- Pending account evidence: authorize a matching property locally, compare identical complete periods and one page/query using Web, Pacific dates and all countries/devices. Check refresh and retention of the last good report on failure. Owner feedback, live OAuth and regional observations remain open. No credentials or private reports in CI. See [evidence changes](PRODUCT_COVERAGE.md).
- At this checkpoint the shortlist, audit handoffs and visual comparison were open. See the later preview above. CI results attach to the SR commit in GitHub Actions.

## Earlier regression archive

**No owner checklist is due.** The [three preview tasks](OWNER_REVIEW.md) replace the full workbook as the request for owner feedback. The [active workflow](DEVELOPMENT_WORKFLOW.md) governs new development. This log preserves prior checks, including unverified live conditions. A case here is not automatically a user assignment or evidence of a pass.

Developer reference only. Use the [workbook](Sherlock-Testing-Guide.docx) to reproduce individual cases. Pages 1-4 are the [beginner guide](Sherlock-Guide.docx). Keep Links and QA separate. Check case 31 before 08 or reimport the full sample in a fresh project. Use fresh data when repeating a cycle.

## Pending owner questions

None due today. For unresolved interactions record the screen, attempted action, references checked, missing result, affected outcome and smallest owner request. Close on receipt of evidence. Invite the first GSC comparison when the project path is ready.

## SR checkpoint and planning review, 28 December 2026

[Initial CI](https://github.com/FouadSarhadi/seo-software/actions/runs/52248463445) exposed a provider test that counted rows from the new coverage table as ranking changes. The test now selects the changes table and verifies the Persian query and both positions. Thirteen focused local checks passed. [CI for 85cce20](https://github.com/FouadSarhadi/seo-software/actions/runs/52249021015) passed all six jobs. Ubuntu 3.12 reported 370 passes, one optional Hazm skip and one warning. Desktop packaging is a separate workflow. No production features were changed in this review.

The following local planning revision only changes documentation. It preserves the historical score and [archived plan](DELIVERY_HISTORY.md). The [product inventory](PRODUCT_COVERAGE.md) is unrated until evidence has been mapped. No owner action is due.

## R7 recovery and account changes, 28 December 2026

- [ ] Follow case 216. Check project, original property and period before sharing a saved action. Leave live files intact.
- [ ] With authorized GA4 properties, select an older snapshot from a different property. Confirm the warning, separate session totals and empty matched session cells in the CSV.

Fourteen focused checks passed. Temporary fixtures covered missing and altered files, restoration after cached reads, older metadata, project boundaries and simulated GA4 property changes. Both guides, 120 browser combinations and type checks passed. Lint passed after removing an unused import. Dashboard and Insights reliability improved within existing coverage. Historical parity remains 62.91/100.

## R7 agency handoff, 28 December 2026

- [ ] Follow case 215. Reopen the action after closing and restarting Sherlock. Check the Persian query, project, source dates, click change and saved instruction in the spreadsheet.
- [ ] Select a later snapshot for the same property. Verify its period and change separately. Try another property and confirm that the CSV states why comparison is unavailable.

Nine focused checks, both guides, lint and type checks passed. The local HTTP workflow checked project creation, import, investigation, action, export, restart, isolation, archive and restoration. The initial negative test placed a query parameter after a URL fragment. Correcting the test confirmed that an unsaved action cannot be exported. No full browser sweep for this report-specific change. Organic Traffic Insights is outside the 43-screen score. Historical parity remains 62.91/100.

## R6 AI sources, 28 December 2026

- [ ] Follow case 214. Check the two answer IDs, the alias on February 4 and the absence of citations on both comparison dates.
- [ ] Use authorized responses from multiple dates. Check a repeated prompt with multiple answers on one date, multiple links on the same domain and one changed model. Verify local UTC grouping and review the underlying answer before attributing a source to a brand.

The new export test caught an invalid download parameter. After correction all ten focused checks passed, including paired CSV, date drill, aliases, timezone boundaries and duplicate domains. Both guides, 120 browser combinations, lint and type checks passed. Sources Overview remains at 62.5 and overall parity at 62.91/100. Representative collection and industry coverage remain open.

## R6 Sensor deviations, 28 December 2026

- [ ] Use case 213 to distinguish a replacement from reduced coverage. Verify the selected date in the export and repeat after narrowing the interval.
- [ ] Check an authorized daily panel with at least nine dates. Compare a week of readings with the median and check any missing days before interpreting alerts.

Nine focused tests passed. An independent calculation on 90 simulated dates with five queries matched all 89 turnover readings and 82 deviations. Both guides, 120 browser combinations, lint and type checks passed. Sensor remains at 62.5 and historical parity at 62.91/100 pending representative category and calibration evidence.

## R6 network evidence, 28 December 2026

- [ ] Run case 212. Match the four arrows at three tiers to the export. Expand new.test and check that second.test becomes a direct source.
- [ ] Use a larger authorized dataset. Compare 18 and 72 domains. Confirm omitted connections remain in the full evidence export and duplicate anchors do not increase the arrow count.

Seventeen focused tests passed. A separate reachability calculation matched all connection classifications on 300 seeded random graphs with cycles, filters, different centers and limits. Both guides, 120 browser combinations, lint and type checks passed. Network Graph stays at 56.25 and overall parity at 62.91/100. Broader coverage and sourced topic categories remain open.

## R6 prospect monitoring, 28 December 2026

- [ ] Complete case 211. Check the original decision, inspect the target links and compare the monitor export with the source files.
- [ ] For an authorized acquired link, compare two dated exports. Confirm a missing observation prompts review without recording a loss. Check the same domain in a separate project for isolation.

Seventeen focused tests passed including active, absent and explicitly lost evidence, project isolation, CSV and unchanged manual decisions. Both guides, 120 browser combinations, lint and type checks passed. Link Building is secondary, so the historical score remains 62.91/100.

## R6 inbound reconciliation, 28 December 2026

- [ ] Follow case 210. Verify the missing alpha.co.ir pair against both files and check that beta.test is the only reported domain loss.
- [ ] Compare two authorized exports with the same collection settings. Sum exclusions, repeated pairs and distinct pairs on each date. Check a prefix or exact URL and trace the downloaded rows. A table filter should leave the reconciliation unchanged.

Seventeen focused tests passed including paired CSV evidence, missing links, conflicting evidence and crawl settings. Both guide checks, 120 browser combinations, lint and type checks passed. Historical parity remains 62.91/100. Referring Domains stays at 62.5 pending broader coverage validation.

## R5 repeated wording, 28 December 2026

- [ ] Workbook 209. Compare a saved draft with one authorized crawl. Inspect skipped pages and matching passages. Confirm the editor selects the original wording, including Persian half-spaces. Edit, save, rerun and reopen the earlier revision.
- [ ] Review the evidence with a writer. Identify quotations and reusable boilerplate. An unavailable comparison or zero matches cannot establish originality.

Thirty focused checks passed including real local fixture crawls, revision changes, source exports, Persian normalization and repeated-source counting. The browser suite passed 120 combinations. Both guides, lint and type checks passed. The source selection button still needs manual review on a real draft. Historical parity remains 62.91/100 and the editor remains 62.5. Broader tone, originality and readability validation remain open.

## R5 writing and export, 28 December 2026

- [ ] Workbook 207. Test Persian letter variants and half-spaces. Cycle through repeated matches, replace one and check the new count after saving. Review which long sentences would actually benefit from editing.
- [ ] Workbook 208. Export Persian HTML and check reading order, list navigation and pronunciation using an assistive reader. Open the text download separately to confirm the original wording.

Twenty-nine focused tests, 120 browser combinations, lint, type checks and both guide checks passed. The browser exercised repeated selections after an emoji. Persian normalization and language-tagged HTML were verified locally. Screen 10 remains 62.5 and historical parity 62.91/100. Tone, originality and independent reader feedback remain open.

## R5 performance history, 28 December 2026

- [ ] Workbook 206. On a project with saved checks, verify the requested and measured URLs, form factor, test version and period. Check that the selected baseline matches the exported run ID. Confirm missing observations remain unavailable.
- [ ] Compare field observations only for the same property URL and equal non-overlapping periods. Review lab variance independently. No paid or live provider checks were run for this batch.

Forty-seven focused tests passed. The six performance tests passed again after adding guards for missing devices and changed sources. Both guides, 120 browser combinations, lint and type checks passed. Site Audit remains 75 and historical parity 62.91/100. Representative field coverage still requires real project observations.

## R5 browser evidence, 28 December 2026

- [ ] Workbook 205. On an authorized test page use the bookmark after dynamic content appears. Compare the two timestamps, title, first H1, count and canonical addresses. Save another capture and reopen the first.
- [ ] Confirm a different query string is rejected. If site policy prevents running the bookmark, record that limitation. Avoid pages containing private information.

Forty-one focused tests, the 120 browser combinations and a synthetic JavaScript page passed. The browser check exercised the capture prompt and verified dynamic fields and a resolved canonical. Both guides, lint and type checks passed. Site Audit remains 75 and historical parity 62.91/100. This workflow requires a user-provided capture and does not render an entire site automatically.

## R5 structured data, 28 December 2026

- [ ] Workbook 204. Check JSON-LD script numbers and any reported error locations against the original response. Export the filtered rows and verify page evidence.
- [ ] Compare an invalid page against later crawls with a corrected script and with the script removed. Confirm that the intended entities remain after a repair. Separately review browser-rendered markup and provider eligibility.

Forty-one focused tests passed. The browser suite covered 120 route and viewport combinations. Both guides, lint and type checks passed. Site Audit remains 75 and historical parity 62.91/100. JSON-LD checks extend the local workflow beyond the saved project list. They cover captured HTML, with separate browser evidence still needed.

## R5 internal links, 28 December 2026

- [ ] Workbook 203. Compare the HTTP error filter with the downloaded source URLs and anchors. Check that repeated links differing only by a fragment count once.
- [ ] Compare the original crawl against a limited run and another after a repair. Verify which links remain, redirect or were removed. Confirm a blocked destination stays unassessed.

Thirty-one focused tests passed, including repeated local crawls and separate ambiguous, truncated and blocked observations. The 120 browser route and viewport checks, guide validation, lint and type checks passed. Site Audit remains 75 and historical parity 62.91/100. This adds deeper evidence beyond the gated reference project list. Large-site export performance remains open.

## R5 duplicate review, 27 December 2026

- [ ] Workbook 202. Review duplicate groups and exported evidence. Compare against a limited crawl and a complete recrawl after changing one title. Check that the missing member prevents a clean result.
- [ ] Confirm intended shared metadata and content with the editor. Look for navigation or layout text captured instead of the real page body.

Thirty focused tests passed including six successive local crawls and an incomplete overlap peer. Both guides, 120 browser route and viewport combinations, lint and type checks passed. Site Audit remains 75 and historical parity 62.91/100. The saved reference covers only the project list. See [R5](R5.md) for rule coverage and limitations.

## R4 competing pages and SEO briefs, 27 December 2026

- [ ] Workbook 201. Compare red car with blue bike in the Top Pages example. Export competing pages and check both dated rows per query. No capture is different from an observed result outside depth.
- [ ] Use a real page in Lost. Check that Generate SEO brief uses the earlier snapshot. Review up to 50 distinct exact phrases ordered by best rank in the full snapshot, then enter your own target URL. Check in-page links against the original results before drawing conclusions.

Nineteen focused tests, 120 browser checks, both guide validations, lint and type checks passed. Reviewed the saved Top Pages controls including Generate SEO Brief. The local action opens a reviewable template. The behavior behind the reference gate remains unverified. Ranking evidence alone cannot establish that another URL caused a loss. Screen 8 stays at 56.25 and historical parity at 62.91/100 because representative traffic estimates remain unavailable.

## R4 rival changes, 27 December 2026

- [ ] Workbook 200. Review both captures for red car. Compare the earlier and current rank pairs with the exported row. Verify each competitor uses the selected match mode. In Compare Domains switch to Paid and confirm the organic comparison disappears.
- [ ] On held-out data check a strict reversal with both domains present on both dates. Ties and changes of presence have separate labels. A comparison uses the report date and Compare with date before current gap segmentation, independent of the chart interval.

Reviewed the saved Keyword Gap and Compare Domains controls. The new comparison extends their local organic analysis. Eleven focused tests passed including all 256 combinations of two sites, two dates and four rank states. Screens 2 and 4 remain at 62.5 and historical parity at 62.91/100. Broader market coverage and observed paid comparisons remain separate.

## R4 matched ranking coverage, 27 December 2026

- [ ] Workbook 199. Compare January 1 and 2, 2026 using the IR mobile sample in Domain Overview and Organic Rankings. Confirm the paired export lists red car once per target. In Organic Rankings select the matching January 2 volume catalog. Confirm that the earlier and current coverage use the same weight.
- [ ] On real data check exact query, device, market and capture IDs. Sum volume times each reached flag and divide by total eligible volume for the same target. Empty or zero total volume gives no percentage. Normalized collisions have no weight. The top cutoff is the smaller of 10 and observed depth.

Reviewed saved Domain Overview, Organic Rankings overview and All Positions controls. Eighteen focused tests passed after fixing the paired download link. The browser suite passed all 120 combinations. Guides, lint and type checks passed. The independent arithmetic fixture keeps four of six searches ranked while weighted coverage changes from 30% to 70%. Screens 3 and 7 remain at 62.5 and overall historical parity at 62.91/100. This measures a fixed query sample. Market traffic estimates remain unavailable.

## R3 lists to briefs and plans, 27 December 2026

- [ ] Workbook 198. Verify selected terms in the project brief. Preview the entire list separately. Compare List only against the English IR snapshot, then open a template for an unobserved phrase. Repeat after changing list membership in a second tab. A stale preview must require a refresh.
- [ ] Confirm an existing tracking campaign remains unchanged. Export the saved plan and check the original list name and market. List plans support 1 to 500 terms. For larger sets, copy a subset into a new list.

Sixteen focused tests passed including manual and observed list plans, market isolation, membership changes and repeated brief collection. The 120 browser checks covered the plan build before the additional brief button. The final brief route was tested separately. Both guides passed structural validation. The saved list reference is trial limited. Screen 26 remains 68.75 and overall historical parity remains 62.91/100. Tag merge and reconciliation across sources remain open.

## R3 keyword strategy measurements, 27 December 2026

- [ ] Workbook 197. Pair the English January 2 snapshot in example-editorial.json with example-gap.csv imported as en-IR. Check zero volume, missing data and provider intent in both layouts and the download. Switch to a different language and confirm the catalog is unavailable.
- [ ] Try a real same-day catalog and compare individual phrases. Check that the entire page remains together when one phrase qualifies. Reapply the catalog after editing a plan. The measurements belong to the view and are not saved into plan revisions.

Fifteen focused tests, 120 browser route and viewport checks, guide validation, lint and type checks passed. The saved Keyword Magic controls and Strategy Builder table and pages informed the review. The local sample verifies data alignment and filtered membership. Screen 24 remains 62.5 and historical parity 62.91/100. Catalog coverage is conditional on matching imports. Live coverage and broader batch reassignment remain open.

## R3 discovery relevance, 27 December 2026

- [ ] Workbook 196. Import [the labelled graph](sample-labels.csv). Check Broad and Focused results and override one suggestion with Keep. Verify the selected relevance after reopening a saved exploration.
- [ ] On new labelled topics, include relevant synonyms missing a seed word. Count missed useful ideas as well as irrelevant branches. Do not rely on the demonstration set for a general accuracy estimate.

At three levels the Persian sample retained all three useful ideas and went from two off-topic expansions to zero in Focused. English retained three of four useful terms in both modes. The synonym vehicle cover still needs manual review. Seven focused tests, guide validation, lint and type checks passed. Historical parity remains 62.91/100 because Search Discovery is outside the atlas denominator.

## R3 Persian discovery and tracking, 27 December 2026

- [ ] Workbook 194 and 195. Import [the book search sample](r3-persian.csv), inspect original spellings and verify the three unique ideas. Confirm the selected phrase in the brief, list and campaign. Reopen the bookmark after saving.
- [ ] Compare an authorized mobile observation with the same exact phrase and market. Keep desktop results separate. Label additional Persian seeds independently for drift review.

Five focused tests passed including a synthetic mobile rank of 1 and exclusion of a desktop capture. The existing labelled depth-three benchmark found three useful ideas in five Persian suggestions and three in three English suggestions. One useful English answer was missed. These tiny samples measure regressions only. Historical parity stays at 62.91/100. Search Discovery is outside the 43 reference states and the existing tracking screen has no new controls.

## R2 search diagnostics, 27 December 2026

- [ ] Workbook 191. Confirm the cars page drops from 60 to 25 clicks as impressions fall from 500 to 390. Compare the filtered download with the table.
- [ ] Workbook 192 and 193. Use dated rows spanning three windows and a query shared by two URLs. Check missing days, other URL evidence and return to Pages. Reconcile with an authorized GSC property later.

Local checks passed for 12 focused tests, both guides, Ruff, mypy and 120 Edge route and viewport combinations including an additional CTR drill in the mobile workflow. The final chart reset has a separate passing route regression. Historical parity remains 62.91/100 because Organic Traffic Insights is outside the 43 reference states.

## R2 saved actions and follow-up, 27 December 2026

Workbook cases 188 to 190 cover reopening an action from a different snapshot, comparing the later period and checking the original and subsequent crawls. Verify your actual property, date coverage and exact URL when authorized data is ready. Do not infer the effect of an action from click changes alone.

Eighteen focused tests passed with one Starlette warning. Coverage includes legacy task migration, editing without losing the baseline, project isolation, incomplete or incompatible snapshots, the measured click difference, crawl evidence and link tasks. The Edge rehearsal exercised the saved action list and rejection of overlapping dates on mobile. All 30 routes passed at four widths. Both guide checks, Ruff and mypy passed. The 43-screen estimate stays at 62.91 because Organic Traffic Insights is outside its denominator.

## R2 decline investigations, 27 December 2026

Cases 185 to 187 cover the path from a losing page to a query, independent ranking evidence, a matching audit and a saved action. Use an authorized property later to compare reporting dates, device and market, verify isolation across projects and periods and check the response time with large crawls. The panel checks up to five recent runs of each type.

Eleven focused tests passed with one existing Starlette warning. The browser rehearsal covered the mobile investigation and saved action, 30 routes at four widths and both export comparisons. The log shows zero page failures and no external requests. Both guides, Ruff and mypy passed. Live Google reconciliation and subsequent performance verification remain open. Organic Traffic Insights is outside the 43-state score, which stays at 62.91/100.

## R1 tracking and backlink history, 27 December 2026

The original screens 41 and 37 matched their saved hashes. Seven tests passed in the compact keyword and backlink suites after moving chart assertions from the legacy application into the Sherlock fixture. The full browser rehearsal passed 30 reports at four widths and both export comparisons. Ruff, mypy and guide checks passed. No live collection.

Workbook checks 182 to 184 cover campaign bounds, missing dates, full-sample history and filtered pairs. Repeat with a longer authorized campaign, including a missed check, and a link export with multiple types and attributes for one pair. Check responsiveness at 90 days on your own project. Screen 37 gains task credit. Estimated historical parity is 62.91/100.

## R1 period controls and return paths, 27 December 2026

- Cases 179 to 181 cover snapshot presets, adjacent periods, report header return and chart history. Check your own property's dates and market labels when live data is available.
- Twelve tests passed across Dashboard, owned workflow, Insights and competitive reports with one existing Starlette warning. The five-report pilot passed at 1440 and 390, including keyboard chart selection and Back. Guide validation, Ruff and mypy passed.
- R1.13 is demonstrated locally. Historical parity stays at 62.87/100. These controls improve the existing workflow without changing the demonstrated accuracy or coverage of its sources.

## R0 and R1 pilot, 27 December 2026

[Feature checks](R_ACCEPTANCE.csv) record the fixed pilot set separately from follow-up and secondary work. Cases 173 to 178 in the workbook cover chart switching, navigation, scope and narrow screens. Compare personal project dates and the intended language by hand. Live property reconciliation, real regional observations, private control outcomes and large crawls remain open.

The five primary references and four related keyword states matched their local hashes. Focused synthetic tests cover project creation and switching, the loss drill, saved evidence and the audit list. The full browser run checked all 30 routes at four widths with zero page failures and no external requests. Both 55-row export comparisons passed. The initial Dashboard help check caught a missing single-project explanation. Both guides were rebuilt and verified after the correction. Keyword Magic now shows at least three full results at 1440 by 900 and stacks groups above results at 390. The new R0 triage classifies 144 unknown entries without claiming their behavior.

## Developer verification

For the five-report layout pilot use `python docs/seo-workspace/check.py tests/test_atlas_acceptance.py tests/test_dashboard.py --pilot`. This runs synthetic desktop and mobile checks without screenshots. Use `python docs/seo-workspace/rehearse.py --pilot --screenshots` locally when inspecting a layout change. Run `python docs/seo-workspace/acceptance.py` after updating the score matrix to refresh the case and interaction registers.

From the SR repository root, use the project Python. Replace the example test files with the ones covering the change. A single pytest node ID also works.

```powershell
.\.venv\Scripts\python.exe docs/seo-workspace/check.py tests/test_competitive.py tests/test_w4.py
```

The command checks tracked changes for whitespace errors, validates both committed guides and runs the selected tests. It exits unsuccessfully if any check fails. Read the short summary and inspect only the relevant file under `.pytest_cache/studio-checks/` on failure. Each check overwrites its own local log. Keep one run active at a time.

- **UI changes** Exercise the affected journey. Add `--browser` for shared navigation, layout, browser behavior or export changes that need the full synthetic Edge rehearsal. It runs all 30 routes at four widths and the scripted journeys without screenshots. Use the browser extra, Node and Edge.
- **Reference work** Inspect the relevant saved HTML locally. Use `--archive "C:/Users/ASUS/Desktop/personal/semrush"` to reconcile the atlas when needed. Add `--paired` for a full screenshot comparison only when useful. Never upload the private archive, screenshots or local logs to CI.
- **Guides** Run `python docs/seo-workspace/build_guides.py` with python-docx 1.2.0 when the source changes. The compact check uses the bundled document Python or uv to compare freshly generated Word content, structure, titles, tables and practice steps with the committed files in memory. Inspect rendered pages for template changes, likely overflow or final delivery. Structural validation cannot confirm pagination.
- **Integration checkpoints** For substantial cross-cutting changes or before local delivery without a push, run `.\.venv\Scripts\python.exe docs/seo-workspace/check.py --checkpoint` instead of selecting tests. This runs full pytest and the synthetic Edge rehearsal. Use the existing quality and build commands in `.github/workflows/test.yml` locally when those areas change.
- **Approved pushes** Foundation checks cover four OS and Python combinations, wheel installation, quality checks and the synthetic Sherlock job. Check the run for the exact pushed commit. Read job conclusions first and fetch only failing steps when needed. The executable workflow remains manual or version-tagged.

### Verification workflow, 27 December 2026

The compact check passed eight competitive tests. Ruff 0.17.6 passed on src, tests and the changed Python scripts. The synthetic rehearsal passed 120 browser checks and scripted journeys with no external requests. Both current guides passed and deliberately altered temporary copies failed. A missing test returned a nonzero exit and the archive option was rejected in CI mode. The workflow parsed locally. Hosted execution is pending an approved push.

## Writing Assistant, 27 December 2026

- Matched the archived entry and editor to screens 11 and 10 by hash. Tested direct creation, Persian punctuation and half-spaces, invalid bodies and saved revisions. The synthetic Edge journey imports a file with a leading blank line and an emoji, replaces only the second identical long sentence and checks the saved result after reload.
- Manual checks 171 and 172 cover a local Persian file and sentence selection. Check keyboard navigation and selection visibility on a long article in your usual browser.
- Estimated parity rises from 62.27 to 62.37. Rich formatting in place and web import remain open.

## SEO Content Template, 27 December 2026

- Verified screen 9 against the saved reference. The focused editorial, extraction and audit suite passed 38 tests with one warning. Guide structure, diff checks, Ruff, mypy and dependency audit passed. Microsoft Word opened a synthetic mixed-language brief and read the expected reference heading.
- Manual cases 166 to 170 cover absent evidence, editing a copy, a permitted reference crawl, sentence lengths, repeated URLs and Persian text direction. Compare a dated reference with the CSV. Visual review on a real assignment is still pending.
- The 43-state assessment estimates 62.27/100. Screen 9 moves from 57.5 to 62.5.

## Competitor and regional coverage, 27 December 2026

Fourteen focused tests passed after clearing a duplicate rival from the new fixture. Edge passed the synthetic journeys and all 120 route checks. Ruff, mypy and guide checks passed. The two-market test checked unavailable counts for disjoint query sets. Workbook pagination remains subject to final review.

- [ ] Workbook checks 161 to 165. Compare daily and monthly history. Check market denominators and open shared keyword evidence. Confirm the plot, table and CSV drop a domain when minimum overlap exceeds its actual percentage. Check a multi-market sample when available.

## Organic Rankings evidence, 27 December 2026

Fourteen focused tests, Ruff, mypy, guide checks and the synthetic Edge rehearsal passed. The position export now excludes rival rows hidden by the target table. The feature fixture verified slot 1 and organic rank 2, including an exact URL with no organic result. Workbook pagination remains subject to final layout review.

- [ ] Workbook checks 156 to 160. Compare distinct matched searches to individual slots, confirm partial words do not count and check a measured zero. Inspect feature evidence in the second corpus and return to the historical view. Test your own brand spellings against known queries and record false matches.

## Keyword Gap scopes and measurements, 27 December 2026

Thirteen focused tests passed, including a scheduled mixed-scope export after restart. Guide validation, Ruff, mypy and the synthetic Edge rehearsal passed. The browser check distinguishes the visible scope selector from hidden saved-view fields. No live market data was used.

- [ ] Workbook checks 151 to 155. Compare a domain with its exact host and one competitor URL. Inspect the two overlap denominators and verify red bike remains unique. Check duplicate catalog rows and measured zero in the filtered export. Repeat with representative site data before relying on market coverage.

## Bulk volume history, 27 December 2026

- [ ] Workbook cases 146 to 150. Import two dated samples from Example. Verify the change from zero, missing term status, CSV and the effect of minimum volume on the main table. Before interpreting real changes, confirm the provider used the same market, units and averaging window.

Nine focused tests passed along with guide validation, Ruff and mypy. The saved batch test checked 1,998 evidence records for 999 distinct submitted terms on two dates. Separate checks cover same-day conflicts, ambiguous rows, unknown values and gaps. Printed pagination remains pending.

## Keyword ideas, 27 December 2026

- [ ] Workbook cases 141 to 145. Verify two direct ideas, three exported source rows, loop removal and the deeper Search Discovery handoff. Compare the earlier date. Repeat with reviewed real captures when available.

Eight focused tests and both guide checks passed. Verify printed pagination at the next layout review.

## Keyword Overview feature history, 27 December 2026

- [ ] Workbook cases 136 to 140. Import example-features.json, inspect the January 2 feature, filter and export. Check the fallback market and incomplete run. Repeat with permitted real captures. The synthetic fixture cannot establish real collector coverage.

Five focused tests passed along with both guide checks, Ruff and mypy. Tests cover collector version, market, project, device and incomplete observations, evidence navigation and export. Pagination is estimated from the workbook structure until the next layout review.

### GitHub checkpoint

[Foundation checks on 8e02bae](https://github.com/FouadSarhadi/seo-software/actions/runs/52103023990) passed all six jobs after fixing report types and replacing runtime Pillow screenshot operations with PNG decoding and comparison. Pillow remains a development dependency for tests and icon generation. The dependency audit covers the runtime. An isolated installation without Pillow passed a screenshot smoke test. These hosted results predate the local feature history work.

## Compare Domains channels, 27 December 2026

Automated checks passed on 339 tests including eight focused competitive tests. Hazm and standalone Chromium were unavailable. Edge passed 120 route and viewport combinations plus the desktop and mobile channel journey with no external requests. All 43 archive hashes matched. Word rendered 4 and 32 pages. Practice page 31 was visually checked and its repeated URL example was clarified after checking the fixture.

- [ ] Workbook page 31, cases 131 to 133. Compare the red searches. Check that a repeated URL adds a result slot without doubling the matched search. Confirm the paid result address.
- [ ] Cases 134 and 135. Check the one-day export and the independently dated link file. An unobserved domain should show unknown coverage. Verify counts on a larger authorized corpus before using them for decisions.

## Saved backlink campaigns, 27 December 2026

Automated checks passed on 339 tests. Hazm and standalone Chromium were unavailable. Edge passed 120 route and viewport checks and saved campaign reopening at desktop and phone widths after the All runs selector was scoped to the link. All 43 archive hashes matched. Word rendered 4 and 31 pages. Practice page 30 was visually checked.

- [ ] Workbook page 30, cases 126 to 128. Open both saved campaigns after importing a newer file. Confirm only the latest match follows the new source and that the history windows reopen correctly.
- [ ] Cases 129 and 130. Check that a newer sample without page B is skipped. An unmatched domain should explain why no source qualifies. No live import should start.

## Backlink history, 27 December 2026

Automated checks passed on 339 tests, including five focused link tests. Hazm and standalone Chromium were unavailable. Edge passed 120 route and viewport combinations and the history drill at desktop and phone widths without external requests. All 43 archive hashes matched. Word rendered 4 and 30 pages. The new practice page was visually checked.

- [ ] Workbook page 29, cases 121 to 123. Check the direct loss drill and the CSV after adding a smaller intervening sample. Absence should never count as a reported loss.
- [ ] Cases 124 and 125. Compare automatic and explicit baselines. Confirm that changing provider labels cannot inflate the distinct pair count. Repeat on an authorized site if available.

## On Page SEO Checker, 27 December 2026

Automated checks passed on 338 tests. Hazm and standalone Chromium were unavailable. All six editorial tests passed again after adding the cleared-crawl CSV check. Edge covered the campaign journey and 120 route and viewport combinations with no external requests. All 43 archive hashes matched. Word rendered 4 and 29 pages. The new practice page was visually checked.

- [ ] Workbook page 28, cases 116 to 118. Use the example domain without a crawl. Check both unknown states, the filtered CSV and the brief preview. Verify rejection of a different domain.
- [ ] Cases 119 and 120. Compare a unique suggestion and a tie with an authorized crawl. Repeat with reduced coverage. Record any incorrect assignment or missing evidence. Account and site checks remain pending.

## Topic Research results, 27 December 2026

- [ ] Workbook page 27, cases 111 to 113. Check that the six suggestions are unique, a price filter returns two rows and the map still shows the connecting parent. Compare the XLSX rows with Explorer.
- [ ] Cases 114 and 115. Save a favorite, add it to the brief and remove the favorite without deleting brief evidence. Check a Persian headline against its linked search capture. Confirm that an unrelated file does not acquire those headlines.
- [ ] With a larger authorized file, compare page two with the full export. Check long Persian phrases and branch scrolling on a phone. Review normalized spellings for unintended merges.

The suite passed 337 tests with optional Hazm and standalone Chromium skipped. The tests reopened the Excel file, checked source paths and verified that the linked search stayed in its original dataset. Edge exercised filtered views, map navigation, favorite actions and 120 report loads without external requests. All 43 reference hashes matched. Word rendered 4 and 28 pages.

## Page history and movement filters, 27 December 2026

- [ ] Workbook page 26, cases 106 to 108. Compare the URL filter, calendar period, shared searches and best position with the exported timeline. Confirm the historical evidence file is for the opened day.
- [ ] Cases 109 and 110. Check the New and Lost paths. With an authorized multi-date file, check a ranking switch, a three-place move and a period containing a day without shared searches. Verify the original filters after returning from a previous URL.

The full suite passed 336 tests with optional Hazm and standalone Chromium skipped. A synthetic URL swap verified the previous evidence date, six places gained and return to Lost. The first browser check selected a hidden saved-view field as well as the visible URL filter. The rerun targeted the visible textbox and passed the history journey at 390 and 1440 pixels and all 120 route loads. All 43 archive hashes matched. Word rendered 4 and 27 pages.

## Bulk Analysis and Best exclusions, 27 December 2026

- [ ] Workbook page 25, cases 101 to 103. Check the three scopes and error rows. Reopen a list on a different sample. Confirm that the old evidence stays available and absent targets have blank metrics.
- [ ] Cases 104 and 105. Reconcile the four candidate rows against the single surviving Best row. Check a real export with missing attributes and compare the unknown and failed columns separately.
- [ ] Try an authorized UTF-8 file with 200 targets on the intended computer. Check the sorted target export, a long Persian URL and the browser Back action after opening a single target.

The full suite passed 334 tests. Optional Hazm and standalone Chromium skipped. Edge verified pasted targets, per-row errors, opening evidence, Best decisions and 120 route loads with no external requests. The file fixture accepted 200 rows, rejected 201 and preserved six input outcomes in CSV. All 43 reference hashes matched. Word rendered 4 and 26 pages.

## Backlink network, 27 December 2026

- [ ] Workbook page 24, cases 96 to 98. Check the active graph, one-tier view, outside-map links and exported pairs after expansion.
- [ ] Cases 99 and 100. Return to the target, open evidence, then verify restore, keyboard selection and touch scrolling. In a larger authorized sample, compare the 18, 36 and 72 domain limits and check a long domain label.
- [ ] Keep domain relevance, category and authority comparisons pending independent data. An empty branch in a partial file cannot establish absence of backlinks.

The suite passed 334 tests with optional Hazm and standalone Chromium skipped. The first browser pass caught a timing issue that could undo the first column change after reopening a menu. Preparing column choices before opening fixed it. The Edge rerun verified the retained selection, graph expansion and return at two widths, and 120 route loads across four widths. All 43 archive hashes matched. Word rendered 4 and 25 pages.

## Matched forecast windows, 27 December 2026

- [ ] Workbook page 23, cases 91 to 93. Match the two synthetic exports. Check all six rows, the shifted dates and the three range distances. Compare the filtered screen against the complete download.
- [ ] Cases 94 and 95. Verify the single exact training row, reject a late feature cutoff and confirm separate project histories. Do not treat the synthetic results as permission to enable a model.
- [ ] When permitted data are available, document the feature version, collection scope, time zone, independent source and the share of records left unmatched. Compare the prepared validation file against the original outcomes before relying on reported errors.

Automated verification passed 333 tests. Optional Hazm and standalone Chromium skipped. The prepared click records reproduced the direct check with mean absolute error 4, baseline error 20 and bias -2. Edge verified the filtered distance and 120 route loads across four widths. All 43 archive hashes matched. Word rendered 4 and 24 pages.

## Keyword grouping and batches, 27 December 2026

- [ ] Workbook page 22, cases 86 and 87. Compare both group orders and the group export. Test a saved batch with Persian spellings and a duplicate line. Verify that reopening it preserves the original phrases.
- [ ] Cases 88 to 90. Test two providers before filtering the primary catalog. Check that a missing row has no reported value and a measured zero remains zero. Change one observation date and confirm that separate dates are flagged.

The group total includes only distinct normalized phrases with one measured row in the filtered population. Comparison uses both unfiltered files. No equivalence between provider definitions is assumed. Saved batches allow 1,000 lines, while direct lookup keeps its 250-line and 13,000-character limits. The developer fixture verified 999 distinct requests from 1,000 lines, 1,998 comparison export records and isolation from another project. The full run passed 322 tests with optional Hazm and standalone Chromium skipped. Four targeted tests passed after adding a separate scope and zero-volume check. All 43 archive hashes matched. Edge verified 120 report loads, saved batch paging and group sorting after the match-mode selector was scoped to its own navigation. Word rendered 4 guide pages and 23 workbook pages.

## Competitive and link controls, 27 December 2026

- [ ] Workbook page 21, cases 81 to 83. Save a Keyword Gap segment, reset and restore, drill to the URL and back. Compare exported ranks with the full evidence, including hidden columns.
- [ ] Cases 84 and 85. Check that the pair table retains the identity column, Ctrl+P or Print / PDF opens a readable preview, and notes still save after reordering. Test touch and keyboard navigation. Check another target for isolation.

The full suite passed 322 tests with optional Hazm and standalone Chromium skipped. Edge verified cancel, apply, reload, reset and forget in the Keyword Gap and Backlinks tables at 390 and 1440 pixels. The route sweep passed 120 loads across four widths with no external requests. All 43 archive hashes matched. Word rendered 4 guide pages and 22 workbook pages. Only applied filters are saved by Save view. Apply columns remembers the display separately in this browser. Check print layout manually.

## Topic Research and Saved Keywords, 27 December 2026

- [ ] Workbook page 20, cases 76 and 77. Check the country switch and the prefilled import form. Verify a page title and crawl date on an authorized project. A title match is independent of country and does not prove rankings or page quality.
- [ ] Cases 78 to 80. Compare a fresh tagged list with a second list. Move two terms, one shared, and confirm that both copies of the shared term keep their own tags. Repeat on a narrow screen.

Developer checks cover separate country files for the same topic, an unmatched market, project isolation, a local crawl, duplicate list names, invalid pasted rows, transfer conflicts and evidence links. After moving the list comparison below the keyword table to preserve evidence links, the full rerun passed 322 tests. Optional Hazm and standalone Chromium skipped. Edge passed 120 route checks and the new intake journeys. All 43 archive hashes matched. The guides rendered to 4 and 21 pages. New topic collection and live site validation remain open.

## Link setup, 27 December 2026

- [ ] Workbook page 19, cases 71 to 73. Check exact page, outbound direction, prefix and exported evidence counts. The three rows for /a represent two distinct pairs.
- [ ] Cases 74 and 75. Check About, switch to the earlier file and confirm a project without samples stays empty. Check the source table and scope picker on a touch screen.

Developer checks covered 43 archive hashes, 120 Edge route loads with no external requests, exact page lookup and About at 390 and 1440 pixels. The suite passed 322 tests with optional Hazm and standalone Chromium skipped. The focused link tests passed again after adding prefix matching. Word rendered the guides to 4 and 20 pages. No live backlink index was tested. Readiness counts represent all observed pairs before filtering, including reported inactive links. The newest sample with inbound observations may predate the most recent import.

## Record each run

Copy this table for each pass. Record the commit from `git rev-parse --short HEAD` in the SR folder. Use Pass, Fail, Blocked or Skipped. On failure, include the project, exact report URL, source ID, filters, steps, expected and actual results. Keep credentials and client data out of shared screenshots.

| Date | Commit | Tester / browser | Case | Result | Actual result, file or screenshot | Retest |
|---|---|---|---|---|---|---|
| | | | | | | |

## Offline checks

All example files in this folder are synthetic. Use the same browser tab unless a step says otherwise.

- [ ] **01 · Launch and isolation.** Double-click [Start Sherlock.bat](../../Start%20Sherlock.bat), leave its console open and visit http://127.0.0.1:8766/. Create projects QA and Empty. Use QA for the sample imports. Check that project switching keeps the selected report and that Empty has no QA records.
- [ ] **02 · Dashboard.** Follow [4B1](PHASE_4B1.md) using [chart](example-chart.csv) and [pages](example-pages.csv) together, property sc-domain:example.test and January 1–28, 2026. Expect 207 clicks across 27 days. January 8 must be missing, not zero. Filter and export a page. Check its dates and source.
- [ ] **03 · Discovery.** Before saving any terms, import [discovery](example-discovery.csv) under SEO > Extras > Search Discovery. Enter car, Google, IR, fa, mobile and January 2, 2026. Select auto, related, depth 3, goal 30 and cap 16. Expect 4 new ideas, jaguar in Review, 3 source links for car price, and an empty next block for car price today. Keep jaguar and apply. Expect 5. Save exploration, reopen it and export its selected rows. Check every parent is retained. See [4B4](PHASE_4B4.md).
- [ ] **04 · Competitive reports.** Import [competition](example-competition.json) in Domain Overview. Follow [Phase 5](PHASE_5.md). Expect 5 queries, 3 target keywords, 4 positions and 2 shared keywords. Open Keyword Gap > Weaker > rival page. Expect a missing crawl notice. Return and verify the same date, competitors, scope and filter. Export both target ranks for red car.
- [ ] **05 · Keywords and tracking.** Create an IR list. Import [keywords](example-keywords.csv) in Keyword Magic Tool 2.0 with locale fa-IR, provider QA and January 2, 2026. Select red car and blue bike across topic groups. Save twice and check two members. Clear selection. Create a campaign for a.test, Google, IR, fa, mobile, collector Fixture starting January 1, 2026. Transfer both terms from the list with that date. Set Through to January 2. Open the dated SERP. In Keyword Overview choose the January 2 top-10 mobile red car observation and verify both target positions and separate paid results. The sample also has a shorter mobile capture on January 2. Inspect measured depth before comparing to the top-10 report. Check January 3 is missing.
- [ ] **06 · Link counts.** Open SEO > Backlinks. Import [links](example-links.csv) for example.test with provider QA and January 1, 2026. Expect 3 inbound URL pairs from 2 referring domains. Export All and count 4 evidence rows. Best should contain one link with anchor More. Open Referring Domains > alpha.co.ir and check both referring subdomains. Outbound should show only external.test. Inspect Anchors, Indexed pages and Network against the CSV.
- [ ] **07 · Gap and decisions.** Add rival.test as the other domain. Open Backlink Gap. Expect alpha.co.ir shared, beta.test unique and gamma.test a prospect. Open gamma.test and save Shortlisted with a note. In Backlink Audit mark beta.test Investigate. Confirm the two workflows have independent decisions.
- [ ] **08 · Repeated and incomplete samples.** Reimport the same links dated January 2. Re-enter rival.test if needed. Save the same gamma.test decision and note again, then change it to Contacted. Expect one prospect with two events. Under Backlinks > All check first and last sightings for January 1 and 2. Import [the smaller sample](example-links-partial.csv) dated January 3. In Link Building expect gamma.test as Previously reviewed and still Contacted. No loss should be inferred. See [Phase 6](PHASE_6.md).
- [ ] **09 · Restart and layout.** Stop with Ctrl+C, relaunch and reopen QA. Verify lists, audit notes, saved exploration and outreach history survive. At narrow width, tables may scroll internally. Navigation and actions must stay reachable. Switch to Empty and confirm no project data leaked.

## Connected checks on an authorized site

Use a separate project for real data. Only run checks with the relevant site and account access. Record unavailable integrations as Blocked.

- [ ] **10 · Site Audit.** Follow [4B3](PHASE_4B3.md). Crawl a controlled test site with a redirect, mismatched canonical and missing title. Open the issue and save a review. Rerun with a smaller cap. Omitted URLs must be unassessed. Correct a title on the test site and rerun with the original scope. Confirm Fixed. Cancel and retry another crawl. Check the crawl in Backlinks > Outbound against the source HTML.
- [ ] **11 · Google.** Follow [4B2](PHASE_4B2.md). Test GSC alone, then GA4 with a confirmed origin and stream. Compare a finalized window against each Google interface with matching property, channel, dates and time zone. Inspect a losing page, expand queries, save a term, export the comparison and repeat the sync. No GA4 sessions should be attributed to individual queries. Inspect a URL and compare Google last crawl, retrieval and local crawl dates.
- [ ] **12 · Local market evidence.** With authorized Iran captures, verify the recorded market, date, engine, device, language, organic depth and fallback status before importing. Manually compare several results and related-search paths with the original captures. Record the files and any mismatches. Missing captures remain unmeasured.

## Phase 7 · Editorial workflow

Use the QA project from case 01. The editor saves locally. These checks do not publish anything.

- [ ] **13 · Research and assignment.** In Keyword Overview import [editorial observations](example-editorial.json). Open Keyword Strategy Builder, choose that bundle and the English snapshot. Expect red car and red car guide together, with two shared organic URLs, and blue bike alone. Switch between the table and page map. Open the two-query group, enter https://example.test/red, preview and create a draft. The same assignment must appear in both strategy views. Without a matching reference crawl expect SERP titles and URLs only.
- [ ] **14 · Topic selection.** Use the [discovery sample](example-discovery.csv) from case 03. In Topic Research choose car. Check the return to car is marked as a cycle. Select car price, add it to the brief twice and verify a single brief item. Open the template from the brief and confirm the selected terms. Changing projects must hide the QA brief and drafts.
- [ ] **15 · Editor and recovery.** Open the red car draft. Type “A red car.” and wait for the Saved indicator. Close and reopen the editor. Add “Read this red car guide.” and save. Compare the revisions. Coverage should gain red car guide. Download the earlier text and check it has not changed. Open the same revision in two tabs, edit one and wait for save, then edit the other. The stale tab must display a conflict and retain your unsaved text.
- [ ] **16 · Persian.** Choose the Persian snapshot. Create a draft for خرید کتاب. Enter خريد كتاب in the body and wait for save. Check the Arabic letter variants match the Persian term and the text reads right to left. Add a sentence longer than 30 tokens and check the clarity suggestion. No plagiarism or AI score should appear.
- [ ] **17 · Observed page check.** On an authorized test site, create a draft for a real page with two query targets. Crawl the page in Site Audit. Choose the crawl in On Page SEO Checker, inspect evidence and accept an idea. Editing a draft must leave the observed result unchanged. After a separate authorized site change, rerun Site Audit. Select both snapshots and compare phrase coverage and findings. An omitted or truncated page must remain unassessed. Optional checks require a saved WordPress inventory or reference crawl in this project. Verify the suggested URL against WordPress and the cited excerpt against its crawl record.

## Phase 8 - Offline reports and exports

Use the QA project offline.

- [ ] **18 - AI Sources Overview.** Import [sample answers](example-answers.json). Enter Atlas Bikes and River Cycles on separate lines and choose Get insights. Expect two and one mentions respectively across three answers. Inspect atlas.test. Both cited URLs belong to one answer (33.3%). Confirm the uncited answer remains searchable. Filter to Fixture A and expect two answers.
- [ ] **19 - Sensor and Domain Rank.** Import [search observations](example-competition.json) in Sensor. Choose Google, IR, fa, mobile, depth 10 and January 1-2, 2026. Expect one shared term, no baseline change value and 66.67% on day two. Inspect red car and confirm slots 2 and 3 changed. Follow Domain Rank. Expect b.test first (1 point) and a.test second (0.5). Verify the panel identifier matches. Filter to green and check for an empty comparison.
- [ ] **20 - Saved views.** Save a filtered Sensor view with Daily CSV copies. Download the same CSV manually. Wait 35 seconds, reload and open Saved views. Compare the indicated file with the download. Restart Sherlock and reopen the saved view. Check filters and snapshot, then switch projects and confirm isolation. Remove the view in QA. The old CSV should remain. For failure recovery use a disposable competitive snapshot, archive it before a scheduled run and check for an error with no replacement CSV.
- [ ] **21 - Offline navigation.** Open SEOquake and check the guide is optional and no extension is installed by Sherlock. Visit all sidebar destinations offline. At actual 200% browser zoom, use Tab, Enter and Shift+Tab to open, filter, save and reopen a report. Record any lost focus, clipped actions or unexpected network dependency.

## Phase 9 - Your local collection checks

Follow the [capture protocol and results sheet fields](PHASE_9.md). Use a new project for the synthetic check and a separate one for real observations. Complete cases 10-12 for your actual site and connected properties when available. Mark unavailable checks Blocked.

- [ ] **22 - Local rehearsal.** In Search Discovery choose Collect from saved Google pages and select [sample-google.html](sample-google.html). Review captures. Expect red car, b.test/item then a.test/item, red car price then red car guide and no ad. Use target a.test, session 2026-01-02T10:00:00+03:30, IR, Test city, fa, mobile and depth 2. Confirm historical replay and review. Save. Open the dated SERP and Sensor. Expect two ranks and no turnover yet. Repeat unchanged without a baseline. Expect the same source ID after restart.
- [ ] **23 - Dated comparison and rejection.** Repeat case 22 with the earlier ranking session selected, date January 3 and second URL https://c.test/item. Expect 50% turnover and an edited URL indicator. Retry with actual market US while requesting IR. Expect rejection and no extra snapshot. Try a future date and an old date without the historical box. Both must fail. Use manual entry with one URL at depth two and a blank Failed related block. Expect partial organic coverage and no inferred related terms.
- [ ] **24 - Real local Google sample.** On the intended host use permitted saved pages for a Persian seed and at least two related follow-ups from the same session. Repeat separately for English. Record the original time, actual region and device. Compare every rank and related phrase before correcting the preview. Record missing, extra or reordered items, including an unseen block. Follow one cycle and a repeated child in the graph. Neither should add another unique result. Confirm the saved rows against the originals after disconnecting and reopening Sherlock.
- [ ] **25 - Freshness and outages.** Restart Sherlock and preview the same files twice, then select Reparse cached files. For distinct files expect zero hits, one hit per file, then zero hits. Record milliseconds separately from live retrieval. Try an unreadable page. Expect rejection without overwriting prior data. For an actual refresh obtain a new authorized capture on a later UTC day and compare the manually counted changed slots against Sensor using the earlier baseline.
- [ ] **26 - Discovery quality.** Copy [sample labels](sample-labels.csv) and label actual branches from held-out Persian and English seeds. Include commercial, informational, ambiguous and unrelated paths. Run the benchmark in [Phase 9](PHASE_9.md) with the CSV path. Record one versus three levels, missed relevant terms, off-topic expansions, extra useful terms per lookup and precision among the first 20. Keep guided review if precision drops or useful coverage does not increase. Return the sanitized results table and any reproducible mismatches.

## W0 and W1 - Report acceptance

- [ ] **27 - Reference comparison.** Follow [the W0 protocol](W0_W1.md) for Projects, Dashboard, Site Audit, Keyword Overview and Position Tracking. Record the source, viewport, zoom, report state and one screenshot per side. Flag unverifiable controls as blocked.
- [ ] **28 - Shared report controls.** Use [55 pages](practice-pages.csv) in Dashboard and [55 keywords](practice-keywords.csv) in Keyword Magic Tool. Set property sc-domain:example.test, provider QA, locale fa-IR and January 1, 2026 for both dates where applicable. Use a second project for isolation. Filter, sort, select on two pages, follow a detail link, return and reload. Compare selected CSV and Excel identities, then compare All filtered. Reorder and hide columns, reopen a saved view and reset. Switch project and source and check for stale rows.
- [ ] **29 - Accessibility.** Repeat with Persian terms, keyboard only and actual 200% zoom. Verify visible focus, chart values, missing days, small-screen table scrolling and return to the same selection.

- [ ] **30 - Dashboard navigation.** Start in Projects with no projects. Click Dashboard and create a project from its empty state. Add a second project. Open /seo/projects without parameters and click Dashboard again. Confirm Dashboard stays active, switch projects, reload and follow Projects then Dashboard. The selected project should survive. Check the Create project action and confirm there is no Home item. Compare with archive screens 40 and 43.

- [ ] **31 - Dashboard overview.** Compare Projects and Dashboard before creating a project. Only Dashboard should show four metric cards and the performance modules. With a project, import [rankings](example-competition.json) for a.test and [answers](example-answers.json). Expect three ranking terms from five sampled queries and two cited domains. Open a term and verify its dated SERP. In a separate example.test project import [links](example-links.csv). Expect two referring domains and three distinct backlink pairs. Compare Site Health with the latest completed audit. Switch projects and confirm that no previous sample appears.

- [ ] **32 - Help beside tools.** Hover over the question mark beside Dashboard. Check that the text explains how to open a report. Use Escape to dismiss, Tab to focus another help button and Enter to pin it. At phone width tap the question mark, then tap outside. Confirm the explanation fits and the active report stays unchanged.

## W1B and W8A — Data providers and position changes

Use page 11 of the [testing guide](Sherlock-Testing-Guide.docx) in a new Practice project. Use no credentials. These manual checks are open.

- [ ] **33 — Import and replay.** In Data providers import [the sample](example-serpapi.json) for example.test, IR, fa and mobile. Expect three searches and two UTC dates. Repeat the import and confirm one entry. Select desktop instead and verify rejection without saving. Switch to a different project and confirm the import is hidden.
- [ ] **34 — Position Changes.** Compare January 2 with January 1. Expect one common query and one improvement from 2 to 1. Inspect both URLs and open the current result. Export Improved and compare its single row to the page. Lost should have no rows. The other keyword in Positions has no earlier measurement. Open Domain Overview and follow Improved back. Check at phone width, keyboard only and 200% zoom.
- [ ] **35 — Related queries.** Reopen the import and select January 2. Explore related searches and questions separately. Verify the return to the original Persian query adds no unique term. January 1 should use only that day's evidence. On a real authorized sample later, follow the [market checks](PROVIDER_PLAN.md#conditions-for-enabling-live-providers) before trusting location or coverage.

## W2

Use the [worked example](W2.md) and a fresh Review traffic project. These are manual checks. Leave them open until you try them.

- [ ] **36 — Compare dates.** In Dashboard, import [chart](w2-chart.csv), [pages](w2-pages.csv) and [page queries](w2-page-queries.csv) together for sc-domain:example.test and January 1–4, 2026. Expect 170 total clicks, 100 in the first two days and 70 in the last two.
- [ ] **37 — Sort Projects.** Sort by Largest click decline. Open Review traffic, confirm the property and look for −30. Choose Review page changes. Expect /cars at −35 and /bikes at +5. Check the property total separately from visible page clicks.
- [ ] **38 — Drill down.** Open /cars. Check 19 visible query clicks against 25 page clicks. Export filtered CSV. Expect −24 for خرید خودرو and a blank change for قیمت خودرو. Save the first query to Recovery, market IR.
- [ ] **39 — Switch context.** Open Recovery in Saved Keywords. Switch projects and return. Confirm the list and snapshots stay separate. At the connected milestone, repeat case 11, switch GSC properties and back, and record the property, dates, filters, stream, channel, time zones, totals and unexplained differences. Never send credential files.
- [ ] **40 — Verify a fix.** Sort Site Audit by Most errors. Use the authorized site from case 10. Review a finding, make a known fix and rerun. Check New, Fixed, Persistent and Unassessed against the original URLs. A smaller crawl must leave skipped URLs unassessed. If configured, compare PageSpeed lab values to their own report and mobile CrUX percentiles to their own collection period.

## W8D · Offline checks

Use [the worked example](W8D.md) and page 18 of the testing guide. These manual checks stay open for later.

- [ ] **66** In Data providers → Check prediction accuracy, upload w8d-check.csv. Confirm demo-v1, training baseline 20 and insufficient evidence.
- [ ] **67** Check test scores against the raw file. Two predictions, three outcomes, average absolute miss 4, baseline error 20, bias −2 and interval coverage 1/2.
- [ ] **68** Open the largest misses. Check the site-e record and export the two summary rows.
- [ ] **69** Repeat the upload, reopen its saved result and check another project for isolation.
- [ ] **70** Change site-c to site-a in a separate copy. Verify rejection and confirm the original is unchanged.

Developer checks on 27 December 2026 included 322 passing tests, two skips (optional Hazm and standalone Chromium) and one Starlette warning. The final focused set passed 22 tests. Edge verified the example arithmetic, reopening and narrow layout, then completed 120 route loads with no external requests. All 43 original hashes and six Best constraints verified. The browser runner now captures all 43 pairs at 1440 and 390 pixels. Both Word guides rendered at four and nineteen pages.

Later, compare permitted forecasts made before their observation dates with independent outcomes. Check time zones, consent, entity IDs, consistent windows, the actual issue date and the independence of test data. A CSV cannot establish these facts by itself.

## W7

See [the worked example](W7.md) and page 17 of the testing workbook. These are manual checks to complete later.

- [ ] **61** In Sensor use the two Cars queries and threshold 65. Expect 1 of 2 queries retained, 66.67% turnover and one flagged date.
- [ ] **62** Restrict the start date to January 2. Both queries qualify but turnover is unmeasured. Reopen a saved two-day view.
- [ ] **63** Follow Open domain movers. Check a.test against the two red car results and verify that only position 2 contributes points.
- [ ] **64** Import w7-answers.json. Group Atlas Bikes with Atlas Cycles as aliases. Expect 3 of 4 answers and two uncited answers.
- [ ] **65** Open the repeated prompt, then the uncited drill-down. Confirm that CSV has two records and retains the overall denominator of four.

Developer checks on 27 December 2026 included 310 passing tests, two skips (optional Hazm and standalone Chromium) and a Starlette warning. Eight focused tests covered panels and their competitive report consumers, including tied ranks of 1, 1 and 3, changing membership, alias collisions and evidence CSVs. Edge exercised the W7 controls and 120 route loads without external requests. The archive run verified 43 SHA-256 values, six Best constraints and paired captures for 39 states. The four remaining browser pairs are 20, 21, 23 and 26. Both guides rendered in Word at four and eighteen pages.

For later live checks use authorized recordings only. Keep exact prompts, model versions, platforms, locale, UTC dates and coverage. Confirm the SEOquake destination and any actual extension behavior separately in an approved browser profile. No extension was installed.

## W6

Use [the editorial walkthrough](W6.md), cases 13–17 and page 16 of the workbook. Keep manual results separate from automated checks.

- [ ] **56** Favorite an idea from car, refresh, add it to the brief, name the plan and create a draft. Confirm the source row and plan revision.
- [ ] **57** Save Vehicles from the English sample. Assign blue bike as a tagged subpage under red car and filter by Guide.
- [ ] **58** Merge the two pages, restore the previous plan, move one term to a new page and check the exported rows.
- [ ] **59** Append a Persian text file, wait for Saved, inspect highlighted passages and compare the formatted preview with downloaded HTML.
- [ ] **60** Restore a draft and reopen the replaced version. Try two tabs and check that a stale save cannot replace newer work. Repeat case 17 with an authorized crawl later.

Developer checks on 27 December 2026 included 308 passing tests, two optional skips (Hazm and standalone Chromium), and a Starlette warning. Eight focused editorial and history tests passed after the evidence and export updates. Edge exercised favorite → brief → plan → draft, Persian direction, autosave, merge and restore. The paired run covered 36 states. All archive hashes and Best constraints verified. The guides rendered to four and seventeen pages.

## W5

Use [the three files](W5.md) in a new example.test project and page 15 of the testing workbook. Manual checks stay open until reviewed.

- [ ] **51** Compare the partial January 3 file with January 1. Two pairs are absent and none are reported lost.
- [ ] **52** Compare January 4 with January 1. Export Reported lost and First in sample separately and check beta.test and new.test.
- [ ] **53** Keep the beta.test pair and mark the referring domain Investigate. Confirm each history separately.
- [ ] **54** On January 4 use Active in Network. Check five domains and four directed edges. Open third.test → second.test.
- [ ] **55** Check rival.test and unseen.test in Gap. Verify unknown coverage and open the gamma.test prospect.

Developer checks on 27 December 2026 included 306 passing tests, two skips (optional Hazm and standalone Chromium) and the Starlette deprecation warning. The focused link tests also passed after adding the comparison chart, review history and 50-target case. The archive run verified 43 hashes and six Best constraints. Edge exercised the comparison, pair review and third-level evidence link at 1440 and 390 pixels. All 120 route loads passed without external requests. Word rendered the guides at 4 and 16 pages.

For a later real-source check, use two permitted exports from the same provider and collection scope. Compare status vocabulary, date, missing fields, external pair counts and referring-domain totals with the raw rows. A provider name alone cannot prove equal coverage. Keep campaign files private.

## W4 and W8C

Developer checks on 27 December 2026 included 305 passing tests, two optional skips (Hazm and standalone Chromium), and one Starlette warning. Nine focused competitive and panel tests passed with the added market and held-out examples. Edge completed the shared-host → Gap → URL → Back workflow at 1440 and 390 pixels and 120 route checks across four widths with no external requests. All 43 archive hashes matched. The paired run captured 15 states. Both guides rendered in Word at 4 and 15 pages. Run tests/test_w4.py with tests/test_competitive.py and tests/test_panels.py, then use the archive and rehearsal commands below. Add --archive with the private Semrush folder to rehearse.py --review to regenerate the reference pairs.

Use [the competitive example](W4.md) and page 14 of the testing workbook. These checks remain open for the tester.

- [ ] **46** Confirm that five searches today yield just one comparable search for January 1. Check both peer rows.
- [ ] **47** Open the two shared searches from Organic Rankings → Competitors. Inspect a rival URL and return to the same filter.
- [ ] **48** Save red car from Weaker to an IR list. Check one term and the original evidence.
- [ ] **49** Export New under Top Pages. Check that two current terms give a paired gain of one. Confirm the subdomain page is unmeasured.
- [ ] **50** Compare the link and AI samples in the same project. Count distinct active pairs and check mentions separately from citations.

For a later live check, keep an independent list of known competitor pages and terms outside the source used to discover them. Record country, date, engine, language, device, measured depth and coverage. Repeat an authorized prompt set by model and language. Record gaps and disagreement. No real-data check blocks W5.

## W3 and W8B

Use the [worked example and files](W3.md) and page 13 of the testing guide in a new project. Mark these checks after trying them yourself.

- [ ] **41 — Filter the catalog.** Import w3-catalog.csv with Example, fa-IR and January 3, 2026. Expect four normalized phrases and a volume sum of 25 over the two distinct unambiguous measured rows. Apply Questions only with خودرو. Confirm one result. A conflicting language or market should explain the mismatch.
- [ ] **42 — Reconcile bulk input.** Check خرید خودرو, red car and missing with minimum volume 20. Confirm both spellings, the filtered term and the missing term in the exported CSV. Save both variants together and check one list entry. Repeating the save should add none.
- [ ] **43 — Compare sources.** Import w3-reference.json and w3-search.json. Open the January 2 Persian search from Fixture and compare. Expect two shared URLs, zero identical positions and 300 seconds between observations.
- [ ] **44 — Track the terms.** Add the first phrase and red car to a Fixture campaign for example.test on Google, IR, fa, mobile from January 1. Repeat the transfer. Check two terms, the January 2 one-place drop, competitor rival.test, ranking URLs, tags and dated results. Repeat with the W2 Recovery list in its own project.
- [ ] **45 — Refresh.** For January 3 export the stale and partial items. Import w3-refresh.json twice. Expect two complete ranks and a later partial attempt with separate evidence. Switch projects and verify ownership.

**Connected pilot** Follow the provider plan with authorized data only. Log actual collection times, locale, missing blocks, retrieval errors and credits separately from offline processing. Confirm the search source against the intended host before interpreting Iran coverage.

## Developer verification record

W3 passed 302 automated tests. Optional Hazm and the separate Chromium check were skipped. One test client deprecation warning remains. Verification covered queue refresh, incomplete attempts, mixed Persian spellings, market mismatch, per-input export, topic drill-down and the GSC-to-tracking journey in Edge. The independent browser run loaded all 30 destinations at four widths with no external requests. All 43 hashes matched. Run `python docs/seo-workspace/benchmark_discovery.py docs/seo-workspace/w3-labels.csv` for the extra offline relevance sample. Results and limitations are in [W3](W3.md).

W2 passed 301 tests. Optional Hazm and separate Chromium checks were skipped and the test client reported a deprecation warning. The independent Edge rehearsal passed 120 route loads at four widths and the Persian decline, export and save workflow with no external requests. The local test site covered a smaller crawl and a verified fix. Simulated Google responses covered project switching, GSC, GA4, PageSpeed and CrUX. All 43 reference hashes matched. The 100,000-row benchmark measured 0.439 seconds cold and 0.194 seconds at the 95th percentile of 30 warm filtered requests. These results apply to the local fixtures only.

Repeat with `python -m pytest -q -rs`, `python docs/seo-workspace/benchmark_report.py` and the archive, acceptance and browser commands below.

| Phase | Checks completed | Still to verify |
|---|---|---|
| 4B1–4B4 | Local fixtures, Sherlock routes, cancellation, review identity, keyword and discovery replay | Real property reconciliation and site checks |
| 5 | Synthetic corpus counts, competitor return path, Edge desktop and narrow widths | Representative local-market corpus |
| 6 | Fixture counts, repeated and omitted prospects, Edge at 1440 and 390 pixels, launcher and dependency checks | Real provider column mappings and production-scale snapshots |
| [7](PHASE_7.md) | English and Persian fixtures, clustering threshold, answer cycles, project isolation, revision recovery and conflicts, three local crawls, Edge at 1440 and 390 pixels | Saved WordPress inventory and a real reference crawl |
| [8](PHASE_8.md) | Answer and panel arithmetic, nine CSV comparisons, restart and archived input, offline Edge at four widths | Actual 200% keyboard journey, usability, scale and live validation |
| [9](PHASE_9.md) | Dated synthetic ranks, parser cache, fallback rejection, duplicate delivery, offline Edge session and bilingual graph replay | Actual Iran locale, Google layout coverage, retrieval timing and held-out relevance |
| [W1B/W8A](PROVIDER_PLAN.md) | Offline import, five movement groups, sample replay, isolation, partial results, API key omission and rejection of key-bearing result URLs, filtered CSV and browser drill-down. Verified all 43 reference hashes. | Checks 33–35, account eligibility, live locale, retrieval cost, retention and measured depth |
| [W0/W1](W0_W1.md) | 43 cases, eight paired layouts, 287 passes, two skips, 120 Edge loads, two-table selected exports and 100k Dashboard benchmark | 35 paired scenarios, 144 witnesses, real account comparison, keyboard and 200% acceptance |

The provider release passed 298 automated tests. Hazm and the separate Chromium check were skipped because those dependencies were unavailable. The test client emitted one deprecation warning. The independent Edge run passed 120 route loads at 390, 640, 1280 and 1440 CSS pixels with zero external requests. It exercised the provider import, Improved and Lost, mobile overflow, help and Dashboard and Keyword Magic downloads. The 43 scorecard rows agreed with the CSV. All 144 unresolved control labels remain open. The two Word files were rendered and reviewed at four and twelve pages.

To repeat the provider checks, run these from the repository root in the project environment. The archive comparison uses the original saved HTML on this machine.

```powershell
python -m pytest -q tests/test_studio_providers.py tests/test_competitive.py
python docs/seo-workspace/verify.py --archive "C:/Users/ASUS/Desktop/personal/semrush"
python docs/seo-workspace/acceptance.py
python docs/seo-workspace/rehearse.py --review
```

The guide release passed 288 automated tests with two skips (Hazm and the Chromium-specific check). Edge verified tooltip placement and keyboard dismissal at 1440 and 390 CSS pixels, plus 120 report loads. Manual touch and live-source checks remain open.
