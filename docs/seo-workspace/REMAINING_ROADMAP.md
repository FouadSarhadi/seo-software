# Sherlock product roadmap | SR2

## SR2 · Data foundation

Project-level feedback, dated query evidence, shared-page suggestions, publisher samples and retained history support are available. Next validate relevance with owner labels across topics before extending ratings to other reports. Test historical coverage as saved days age. Keep unavailable sources separate from measured zeros.

**Current acquisition checkpoint** — unified GSC and public relevance, saved Google traversal and landing-page evidence. Evaluate other industries and Persian brand ambiguity before generalizing. Next assess false positives on unseen seeds and retain source-specific dates and geographic confidence for competitors.

**Current priority — validate data acquisition before advancing to more tabs.** Follow the evidence gates in [the source plan](PROVIDER_PLAN.md). Desktop checks only for now. Keep language, country hints and observed geography distinct. The tab order below resumes after the evidence review.

**Data providers** now has a [source inventory and ordered wiring plan](PROVIDER_PLAN.md). The new keyword feeds already appear in Keyword Magic. Keep engine-specific CSV reports and public snapshots separate until their destination tabs have scope filters, provenance and missing-data handling.

## Current checkpoint

Site Audit now groups repeated findings, prioritizes repairs with available GSC signals, explores beyond sitemaps and compares sampled browser output. AI policy checks run automatically. Custom page budgets work for new and saved audits. [Verification evidence](TEST_LOG.md) distinguishes the live 224-URL inventory from the later store fixtures.

**Open work for Site Audit** includes validating provisional scoring weights across projects and improving coverage for scripts that need live network access. For catalogs that exceed one run, consider resumable jobs and incremental recrawls. These are backlog candidates. No full 50,000-page run or external benchmark has been established.

## Delivery policy

**Current delivery order** — Work one tab at a time from the supplied premium screens and narration. Map, implement, compare and offer that tab for manual review before advancing. [Keyword Magic](SR2_KEYWORD_MAGIC.md) and [Site Audit](SR2_SITE_AUDIT.md) have working SR2 builds. Use the [short review list](SR2_OWNER_REVIEW.md) for feedback. The next tab follows the next supplied reference set. Earlier cross-journey handoff timing below is superseded. Keep the milestone inventory as a dependency backlog.

Planning baseline 28 December 2026, SR checkpoint `85cce20`. This is the active order. [Previous W and R plans](DELIVERY_HISTORY.md) retain the technical backlog and evidence. Their batch order, repeated sign-offs and next-step instructions are retired. No milestone below is marked delivered by writing this plan.

**Goal** — A private daily SEO workspace. An SEO practitioner should be able to enter a site or keyword, get a useful report, decide what to do and return later without learning the storage system. Follow the saved Semrush SEO toolkit closely. Keep Projects and SEO Dashboard separate, omit Home, keep reports in their own sections. Preserve existing toolkit navigation. Defer replication of unrelated toolkits, sales, multi-tenant administration and client access. Much later, a client dashboard may expose selected read-only analytics with separate access controls.

**Project preview on SR.** M0 is mapped in [Product coverage](PRODUCT_COVERAGE.md). M1 and the project and Search Console slice of M2 are integrated for the first local journey. Projects saves the site and research defaults. Dashboard offers consent, property selection, sync, saved results and CSV recovery. The [practice launcher](../../Try%20Sherlock.bat) uses disposable examples. The saved Projects and Dashboard captures and [Semrush connection guide](https://www.semrush.com/blog/semrush-google-search-console/) informed the two entry points. The local OAuth client step is specific to Sherlock.

**Three local journeys available.** Keyword Magic can turn a saved search into a scoped catalog, filter questions and send a shortlist to a brief or plan. Site Audit orders issues and follows an affected page through a bounded rerun, comparison and Dashboard return. [Try the preview](OWNER_REVIEW.md). The regional search path accepts saved observations. There is no live Google harvesting or automatic editing of user sites.

**M1 local release** — The [five-screen review](M1_VISUAL_REVIEW.md) covers the common frame, scope, handoffs, source gaps and the Domain Overview transfer. The three preview journeys are available through the Windows launcher. Live owner feedback remains open.

**M2 Google refresh** — Dashboard and Organic Traffic Insights record sync history and retry interrupted updates. Daily or weekly collection is opt-in per project and property while Sherlock is open. A live 56-day property sync passed direct period, page and query comparisons. GA4 and unattended refresh remain fixture-tested only. [Source behavior and limits](GOOGLE_REFRESH.md).

**M2 regional evidence** — [Search Discovery](REGIONAL_SEARCH.md) reopens scoped searches, carries dated branches into follow-ups and provides partial-result retries. The controlled journey reaches Keyword Magic. On the intended host, check a real local sample against the visible results and evaluate relevance. No paid source or automated Google search is required.

**M3 site queries** — [Keyword Magic](OWNED_KEYWORDS.md) now combines saved GSC queries with optional catalog evidence. The Persian seed, plan, linked brief and fresh tracking observation have a controlled regression test.

**M3 planning** — Saved lists can now be checked against existing Search Console pages. The [planning review](OWNED_KEYWORDS.md) covers the two Strategy Builder views. Automated flows are working. Visual coverage of this journey is partial.

**Next** — Finish one recognizable keyword journey before broadening the interface. Compare the populated and empty states from Keyword Magic through Saved Keywords, Strategy Builder, the linked brief and tracking with their private references. Address the biggest differences in navigation, page structure and primary actions first. Include labelled Persian and English groups, intent, shared organic results and inspectable competitors in the same flow. Repeat for the Dashboard investigation and audit journeys before requesting user testing. Continue technical work independently wherever a reference or source is missing. Follow the [development workflow](DEVELOPMENT_WORKFLOW.md).

## Start with a real project

The first version to judge starts at Projects. Create a project with its canonical domain and scope, choose the target market and language, then open its Dashboard. Projects include all devices. Narrow a specific measurement when required. Offer Connect Search Console first, existing GSC exports second, and a way to proceed with an allowed crawl alone. Show which reports each choice unlocks. Keep the connection and refresh controls in the project context. Do not require visiting a provider console inside Sherlock before seeing a report.

Use the current connection, property selection, sync and import paths first. Inventory existing project data and reuse it before collecting anything new. Verify the selected property against the site. Display source, last successful refresh, available dates and coverage. Preserve the last good snapshot during sync or failure. Show a useful first report as soon as one input is ready. Connect GA4 later for landing-page outcomes. Keep unconnected cards actionable and keep regional competitor measures separate from private GSC observations.

**First real-data checkpoint completed.** The authorized Search Console property has a saved 56-day report and independent checks. Reuse that local evidence. Keep credentials, account results and private references out of Git and CI. New properties, live GA4, regional relevance and later outcome checks remain separate dependencies.

## First usable release

Deliver one installable or launcher-accessible SR build on Windows. No new installer requirement. The following three jobs are the first owner review, starting with the owner-created project above. For independent testing offer a separate, clearly labelled practice project with resettable local data. Keep sample data isolated from real projects, exports and historical trends. Reuse the existing W2, W3 and audit examples. No provider credentials should be needed for the rehearsal.

1. **Find a loss.** Open Projects, choose a site, reach SEO Dashboard, open a losing page, inspect its Persian query, save an action and return to the original period. With W2, clicks go from 100 to 70, cars lose 35 and bikes gain 5. The query loses 24 within cars. Do not add that loss again. The empty state should lead straight to connecting or importing Search Console.
2. **Research a phrase.** Enter a Persian seed, choose IR, language and device, see relevant groups and questions, filter, inspect a result and save a shortlist. Reopen the list and send a term to tracking or a brief. Offer a clear acquisition step if the chosen scope has no data. No hidden switch to US or English.
3. **Find a technical fix.** Enter an allowed site, start a bounded crawl, see progress, open a priority issue, inspect an affected URL, verify a recrawl and return to the project. Use a local test site for the automated run. Unvisited pages remain unassessed.

**Usable means** each path works from normal navigation and a direct link, preserves scope through Back and reload, handles empty, partial and failed acquisitions, and offers a meaningful next action. Validate populated, empty and error states, keyboard and mixed Persian/Latin text. Check desktop and phone. Require an actual run against local sources, not just mocked cards. Clearly separate what was replayed, collected and inferred. No account setup wizard, CSV preparation or reading a manual to try the practice project. Each path may ship early for optional feedback.

**Owner feedback** — Deferred until the core journeys follow familiar Semrush navigation and report layouts end to end. Use the developer checks below in the meantime. Keep the [owner walkthrough](OWNER_REVIEW.md) for later and the [regression archive](TEST_LOG.md) for developers.

## Reference method

- Primary local archive is `C:\Users\ASUS\Desktop\personal\seo tools\semrush`. Its SEO tree contains 42 primary HTML files. The supplemental `C:\Users\ASUS\Desktop\personal\semrush\seo` has the same 42 by content hash plus Projects under `projects`. Preserve both. The [atlas](index.html), [screen matrix](SR_SCREEN_MATRIX.csv) and [interaction register](W0_WITNESSES.csv) index the work. Keep the private archives, session data and raw screenshots out of Git and CI.
- For each report family open its saved HTML and resources locally before design decisions. Inspect DOM order, computed layout where styles survive, labels, navigation, density, charts, table columns, drawer and empty states. Use equivalent viewports and representative synthetic data. Start with 43 Projects, 40 Dashboard, 3 Domain Overview, 17–19 Keyword Magic and 42 Site Audit. Use the saved reference as the default. Document any departure for missing data, accessibility, Persian text or an explicit owner preference.
- Compare first viewport, scroll, focus and actual tasks side by side. A DOM snapshot can prove a visible control, not the result of clicking it. For every unclear interaction or missing state, research it online before designing it. Start with Semrush help, product tours and release notes, then reputable walkthroughs with a visible action and result. Record the URL, date or version, and what the evidence establishes. Prefer the saved version when a newer UI differs. If evidence still falls short, assign the smallest specific question to the owner with the screen, action and missing outcome. Request a screenshot or short demonstration once, and continue independent work. Record before, action, after and Back. Keep unobserved outcomes open. Group repeated controls by behavior, retain per-screen evidence. Do not block unrelated work on gated controls. Do not import vendor scripts, account content or private assets into the app.
- Of 144 unresolved occurrences, 56 are P0. Triage those affecting the three paths first. Then address Keyword Magic topics, Strategy Builder pages, Backlink Audit overview and Dashboard. Measure verified outcomes and remaining coverage separately. No score for new menu labels.

**Interface rule.** Match Semrush's existing report structure, terminology, hierarchy and interactions wherever the function is known. Add original interface only for independently developed capabilities or necessary local replacements for paid or inaccessible operations. Fit those into the nearest existing report using the same interaction patterns. Research gated behavior before choosing a local equivalent. A subscription prompt is not the specification. Avoid extra setup pages, competing dashboards or developer controls in the primary path.

## Milestones and exit evidence

The order is by usable outcome. M2 supports M1 immediately. Work on later capabilities can proceed when external checks are blocked. Close a milestone only against its evidence, with dependencies explicitly carried forward.

### M0 — Establish the baseline once

Reuse [current acceptance evidence](R_ACCEPTANCE.csv), [historical scorecard](SR_ASSESSMENT.html), existing CI and focused checks. Map the fixed product inventory to existing behavior and tests, pending work and external dependencies. Record the current build, comparison examples and first three journeys. Produce one concise baseline. Defer new automation infrastructure unless it removes recurring work. Exit when a developer can identify the next missing step and its proof. No separate sprint for scoring.

### M1 — Familiar workspace and first usable release

Reuse Sherlock templates, navigation, report controls, Dashboard, Insights, Keyword Magic, Saved Keywords and Site Audit. Deliver the project-to-GSC path first. Inspect the five pilot screens as each becomes relevant. Rework shared header, scope selector, navigation, tabs, KPI cards, date controls, interactive chart legends, table filters, selection, drill-down and recovery states in the actual three paths. Keep the main action obvious. Put advanced provenance and source management behind details. Include a one-step route to the appropriate source when data is unavailable. Check transfer to Domain Overview to prove reuse. Exit with the three journeys above, visual comparison and a runnable owner preview. Expand shared patterns across remaining families with their milestones.

### M2 — From input to result

Reuse [provider plan](PROVIDER_PLAN.md), observation bundles, source adapters, crawl engine, local captures, owned sync and history. Make domain or seed entry resolve suitable saved data, freshness and supported acquisitions. Begin Search Console connection and import inside M1, alongside site crawl and existing local search samples. Then add refresh, cancellation, retry, incremental storage, scheduling and source health. Show market, device, date and coverage in the report. Keep advanced import/replay available. The same app runs on a local machine or server in Iran. No dedicated VPS subsystem.

For each new source verify access terms, supported geography and language, freshness, limits, cost and failure behavior before enabling it. Prefer permitted no-cost sources and user-authorized accounts. No paid fallback. Pilot actual observations before promising automation. Exit when a second analysis can reuse or refresh a source, a failed refresh preserves prior results, and wrong-market, partial and stale data remain distinguishable. Real regional and credential checks can stay pending. Start accumulating authorized history early.

### M3 — Keyword discovery to content and tracking

Reuse discovery traversal, question extraction, keyword views, list storage, strategy and campaigns. Combine related searches, questions, suggestions where permitted, GSC and available keyword metrics. Preserve raw Persian spellings, label normalization and explain groups. Expand only relevant unseen nodes. Cycles, duplicates and retries never consume the unique-result target. Bound depth, work and cancellation separately. Support broad, phrase, exact, bulk and topic views, intent, SERP overlap, group edits, tree navigation, competitor inspection and list-to-plan handoff. Exit on a labelled Persian topic with an English control, a cycle, sparse demand data, a saved plan, linked brief and later tracking observation. No inferred volume from occurrence counts.

### M4 — Audit, prioritize and verify

Reuse the crawler, audit rules, rendered observations, performance comparisons and issue history. Complete crawl controls, robots, sitemaps, canonicals, redirects, indexability, structure, duplicate and near-duplicate content, internal importance, orphan candidates, international and image checks, structured data and on-page recommendations. Prioritize by impact, affected pages and owned performance. Exit on a controlled site with known defects, capped crawl, changed rendering, fixed URL, omitted URL and verifiable export. Keep field and lab results separate.

### M5 — Daily owned-site management

Reuse project summaries, GSC and GA4 sync, saved investigations and tracking history. Deliver portfolio trends, alerts, rank movement, CTR opportunities, competing pages, decay, recurring reports and measured outcomes. Make refreshing, opening a problem and following up one continuous workflow. Verify daily totals, property switches, timezone and channel handling, no query-level session attribution, and separate before/after evidence. Validate one authorized property on the intended host when available.

### M6 — Competitors and links

Reuse organic panels, comparison scopes, page campaigns, link ledgers, graph and prospect review. Discover competitors from common searches and accessible pages, gather comparable samples over time, surface top pages, ranking changes, keyword gaps, link gaps and outreach opportunities. Include domain, prefix and URL scope. Exit when a user can start with a site and trace an opportunity through dated results or links to a next step. Verify against withheld observations and missing coverage. Global traffic, authority, toxicity and KD require a credible source or independently validated model. Leave unsupported measures unavailable.

### M7 — Content, AI visibility and market context

Reuse briefs, editor, topic research, citations and Sensor. Connect competitor evidence to Persian briefs, writing review and page verification. Add honest sample-based visibility, rank and volatility comparisons. Separate mentions, sources and citations. Verify against edited drafts, changed model and date, uncited answers, incomplete samples and a known coverage outage. Evaluate the [optional skills study](SEO_SKILLS_DECISION.md) after the preview. No agent dependency for core analysis.

### M8 — Release and real-world checks

Resume deferred [R7](R7.md) work. Include large imports, bounded crawls, restart and recovery, project isolation, accessibility, mixed scripts, Windows launch and package smoke tests, backup and restore. Use synthetic scale comparisons in CI where suitable. Confirm representative .ir access, market/device observations, GSC and GA4 and real operator feedback on the intended host. Record unresolved dependencies and supported limits before any production claim. An owner review is not a substitute for developer regression tests.

## Deferred work

Keep additional exports, low-impact refinements, cosmetic edge cases, speculative metrics, client reporting and secondary integrations in the backlog until a user journey needs them. Bring forward data loss, incorrect calculations, scope leaks, inaccessible primary actions and blockers immediately. The older 87–93 scenario is neither a forecast nor a release gate.
