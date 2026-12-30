# Product coverage v1 | fixed before implementation

This is the frozen scoring baseline. See the [SR2 roadmap](REMAINING_ROADMAP.md) for current delivery and [test log](TEST_LOG.md) for verification. Passing checks alone does not revise the comparative score.

## Two different questions

**How close is the reference UI and functionality?** Keep the [43-screen historical series](SR_SCREEN_MATRIX.csv) and [scorecard](SR_ASSESSMENT.html). The last estimate is **63.41/100**. For each state score layout, task, controls and data on 0–4 with weights 25, 30, 20 and 25 percent. Average states within each family, then the 25 families equally. Reassess at milestones only where changed evidence supports a rating. Track unknown controls in the [interaction register](W0_WITNESSES.csv). UI presence alone gives no equivalence credit.

**Can I use it to do my job?** Use the 24 product outcomes below. Fixed maximum 100 points. The [evidence map](PRODUCT_EVIDENCE.csv) records **36.85 known points at 866ad8a** then **39.85 at 36b97d2** then **44.35 in the three-journey preview** then **45.85 after the M1 visual review** then **49.30 after M2** and **50.30 with the M3 site-query journey**. All assess 97 of 100 weight. H1 (3 points) awaits owner experience. Do not normalize to 97 or treat these as final percentages. Run `python docs/seo-workspace/product_progress.py` to check the inventory and reproduce the arithmetic. Evidence levels are human judgments.

| Outcome | Before to preview | Example and limit |
|---|---|---|
| UI1 | 55 to 75 | [Project tests](../../tests/test_dashboard.py) and [browser journey](review.cjs) show saved market settings and navigation into a saved decision. Real project feedback pending. |
| D1 | 55 to 75 | [Google verification](GOOGLE_REFRESH.md) reconciled both 28-day periods and a page and query drill-down on a live property. [Simulated GA4](../../tests/test_insights.py) still needs an authorized real property. |
| D2 | 30 to 75 | [Regional tests](../../tests/test_local_capture.py) and [browser rehearsal](rehearse.cjs) cover a later observation, mixed dates, saved history, scope mismatches, partial retries and Keyword Magic. Real regional search relevance remains open. |
| H2 | 30 to 55 | [Browser journey](review.cjs) starts empty and opens Search Console setup, then imports the sample and investigates a loss. Live consent recovery pending. |

| Outcome | Project preview to three journeys | Example and limit |
|---|---|---|
| A4 | 55 to 75 | [Crawl checks](../../tests/test_studio_audit.py) order the issue queue and preserve the original URL and rule through verification. An unseen URL stays unassessed. Priority reflects a local heuristic, pending calibration. |
| J2 | 55 to 75 | [Persian fixtures](../../tests/test_discovery.py) test shortlist, scope and tracking with later observations. [Practice](rehearse.cjs) tests a question through a saved list, brief and plan. [Site queries](OWNED_KEYWORDS.md) now link a Persian shortlist to a saved plan, brief and subsequent observed mobile rank after restart. Real regional relevance remains open. |
| J3 | 30 to 75 | [Practice](rehearse.cjs) follows the missing title to the affected page, repairs the fixture, reloads the comparison and returns to the Dashboard. [Ordinary crawl](../../tests/test_studio_audit.py) repeats the original scope. Real sites pending. |

Each changed outcome weighs five points. The increases contribute 1.00, 1.25 and 2.25 respectively. The controls and sample checks do not prove large-site accuracy, search demand or live collection.

The [M1 visual review](M1_VISUAL_REVIEW.md) raises UI2 from 30 to 55, worth 1.50 known points. The five controlled pilots now include shared website and keyword entry, saved scope, periods, charts, interactive tables, source recovery, Back and project choice. UI3 remains at 30 pending a broader focus and mixed-script review. Two measured layout changes move the independent 43-state estimate from 62.91 to 63.41. No data or owner credit was added.

The [74 recorded acceptance checks](R_ACCEPTANCE.csv) at planning time contain 67 local and seven external checks. They are evidence candidates, never the denominator. A separate test per edge case does not raise the score.

## Product outcomes

The proof column names an existing starting point or the needed evidence. It does not assert passage. M1 uses parts of later outcomes, with final evidence recorded once for each ID.

| ID | Points | Outcome and minimum demonstration | Proof to inspect |
|---|---:|---|---|
| UI1 | 5 | Find a project and the separate Dashboard, switch sites and return with scope intact | 43 and 40, pilot |
| UI2 | 6 | Use shared scope, charts, tabs, tables and drills on populated and empty reports | 3, 17–19, 40, 42 side by side |
| UI3 | 4 | Navigate priority reports on mobile, keyboard and mixed RTL/LTR text | Focus, Back, overflow and text review |
| A1 | 5 | Locate page and query losses with comparable periods and competing explanations | W2 and R2 |
| A2 | 5 | Expand a seed into relevant groups, questions, variants and intent | W3, labelled Persian control |
| A3 | 4 | Build and edit a topic tree, assign pages, prioritize terms and draft a brief | 9, 12–13, 20–26 |
| A4 | 5 | Prioritize crawl issues and distinguish verified fixes from unassessed pages | 14, 42, R5 |
| A5 | 4 | Discover peers and compare pages, ranking ownership, keyword and link gaps | 1–8, 27–38 |
| A6 | 2 | Review writing, AI citations and volatility without conflating observations | 10–11, 15–16, 39 |
| D1 | 6 | Connect GSC at project creation, verify the first Dashboard, then import and refresh GSC and GA4 within property and time scope | W2, authorized account |
| D2 | 5 | Acquire permitted search observations, related queries and market-specific history | W3, W8, IR host |
| D3 | 4 | Collect HTML, rendered pages and performance evidence with bounded retries | R5 and real site |
| D4 | 5 | Refresh dated competitor and link samples with usable coverage and deduplication | W4, W5 and R6 |
| J1 | 5 | Complete decline investigation, action and later comparison after restart | First preview task 1, R7 |
| J2 | 5 | Carry seed through shortlist, plan, brief, tracking and refresh | First preview task 2 |
| J3 | 5 | Carry site through discovery, audit, repair verification and dashboard return | First preview task 3 |
| Q1 | 4 | Reconcile source, denominator, raw variants, period and exports independently | Hand-calculated examples and source IDs |
| Q2 | 3 | Preserve unknown, missing, partial, unassessed and measured zero throughout | Sparse and failed samples |
| Q3 | 3 | Validate labels or estimates on held-out observations and suppress unsupported metrics | W8D and regional evidence |
| R1 | 4 | Isolate projects and accounts, recover from interruption and damaged evidence | R7, recovery rehearsal |
| R2 | 3 | Complete large imports, pagination, cancellation and exports within measured limits | M8 benchmark |
| R3 | 3 | Launch and upgrade the Windows build, restore a backup and use it on the target host | Installed build record |
| H1 | 3 | Complete three preview tasks without a walkthrough or developer help | Owner observation |
| H2 | 2 | Recover from a missing source through contextual help and a next step | Empty and failed state walkthrough |

Weights by dimension are UI 15, analysis 25, data acquisition 20, journeys 15, quality 10, reliability 10 and help 5. IDs here are local to this table. R1–R3 rows refer to reliability, separate from the former R cycles.

## Scoring discipline

For each ID record the build, concrete input, expected result, actual result, evidence link, weakest unsupported step, dependency and date. Apply the highest level demonstrated for the outcome as a whole. A single subfeature cannot stand in for a complete journey.

| Credit | Evidence |
|---:|---|
| 0% | Reviewed and absent |
| 10% | Entry or contract only |
| 30% | A real step works, with material steps missing |
| 55% | Complete outcome demonstrated on controlled fixtures |
| 75% | Integrated from normal user entry through saved result or handoff with relevant error states |
| 90% | Independently confirmed on representative inputs including the intended market where relevant |
| 100% | Meets documented release criteria on the target setup, with stable repeat behavior |

Sum points multiplied by credit. Keep unreviewed distinct from absent. Until every row has been reviewed, publish assessed weight and known points only. Keep externally blocked rows in the denominator and name the missing evidence. Group blockers as local engineering, owner/account, regional host, data history or optional provider. Do not invent thresholds for unavailable data. A regression can lower credit. Freeze this inventory for the cycle. When scope materially changes, version it and display both baselines before switching. Report a working example alongside every numerical change.
