# Sherlock documentation

Start topic selection in [Data providers](PROVIDER_PLAN.md). Use [Google refresh](GOOGLE_REFRESH.md) for the difference between retained history and recent keyword metrics.

**Data providers → Collect keywords** runs topic discovery and saves a local report with CSV, Excel and Keyword Magic access. Country is optional. [Collection guide](PROVIDER_PLAN.md).

[Data providers](PROVIDER_PLAN.md) · [Prioritized source inventory](PROVIDER_INVENTORY.csv)

**SR2** · [Keyword Magic Tool](SR2_KEYWORD_MAGIC.md) · [Site Audit](SR2_SITE_AUDIT.md) · [Connect Search Console](OWNER_REVIEW.md)

For implementation evidence, see the [development log](../IMPLEMENTATION_LOG.md), [regression log](TEST_LOG.md) and [capabilities](../CAPABILITY_STATUS.md). Earlier phase documents describe individual checkpoints.

[Beginner guide](Sherlock-Guide.docx) · [Current walkthroughs](SR2_OWNER_REVIEW.md) / [Developer workbook](Sherlock-Testing-Guide.docx) · [Current roadmap](REMAINING_ROADMAP.md)

The question marks beside the 30 SEO tools use [the guide descriptions](../../src/seo_analysis/ui/guide.py). To update help, edit that file, keep [workbook steps](practice-checks.txt) aligned with the test log and run `python docs/seo-workspace/build_guides.py` from the repository root with python-docx installed. Follow the [development workflow](DEVELOPMENT_WORKFLOW.md) for structural checks and selective visual review. The generator checks the report names against the menu.

## Keyword research and tracking

Use [the W3 guide and samples](W3.md) to compare imported keyword metrics, track a saved phrase, compare search sources and refresh missing observations. The workbook covers checks 41–45.

## Investigate a search decline

Open [W2](W2.md) for a four-day example, expected totals and how to interpret incomplete evidence. The testing workbook covers cases 36–40. See the [product inventory](PRODUCT_COVERAGE.md) for delivery priorities.

## Data providers and position changes

Follow [the provider plan](PROVIDER_PLAN.md) for the offline import format, candidate evaluation and score changes. Use [the Persian sample](example-serpapi.json) with **example.test**, **IR**, **fa** and **mobile**. Tests 33–35 in [the log](TEST_LOG.md) cover import, comparison and discovery.

## Phase 1 atlas

[Running manual test log and acceptance checklist](TEST_LOG.md)

Open [the screen atlas](index.html) in a browser. It runs from the checkout without a server, account, external API or network connection. The sidebar navigates the specification; the shaded layouts are annotated wireframes. Start with [Projects](index.html#screen-43), [Dashboard](index.html#screen-40), [Site Audit](index.html#screen-42) and [Keyword Overview](index.html#screen-22). The report tabs in the atlas represent captured states; compare the “Layout and local tabs” field and observed controls before turning those tabs into production navigation.

## What is frozen

The baseline is the December 2026 archive of 43 primary HTML pages from the SEO toolkit and DS commit `affd6f1689558bda58919bf13a9eb338fc3060be`. The atlas assigns each file to one of 25 captured report families. The additional sidebar entries are Organic Rankings 2.0, SEOquake, Organic Traffic Insights and Link Building. The Projects entry is distinct from Dashboard. “Link Building” can be a group heading or an outreach destination. Keep these identities distinct when implementing routes.

The source pages contain three sidebar variants. Variant 1 is the default DS reference because it is the most frequently captured and includes every destination in the observed union. The variant chooser lets a reviewer inspect the other arrangements. Preserve the selected project for project/campaign tools and the selected target and effective market for ad hoc tools.

The atlas includes screen zones, example metrics on the three primary layouts, the captured table headings and a normalized list of named controls per screen. Some report bodies contain duplicate widget headings. Collapsed/gated states, unnamed icons and unobserved outcomes need a separate visual or manual witness. Repeated row actions and dynamic topic controls are grouped. The [coverage view](index.html#baseline) shows the denominators and uncertainty. A wireframe or proposed binding does not count as implemented product parity.

## Use the contracts

1. Choose the report and capture state. Read its evidence grade, analyst task, data requirements and acceptance example. The file reference is relative to the original archive; hashes allow later reconciliation without distributing the archived pages.
2. Read the proposed DS handoff and its owning code. The [action and metric contracts](index.html#contracts) specify triggers, IDs, results, return context and failure behavior. Named controls are mapped to candidate operations; unresolved controls explicitly require observation.
3. Walk [three analyst journeys](index.html#journeys). A transition opens the contract, the originating report or the destination. Job failures, market fallback and a capped crawl must remain distinguishable from a measured zero.
4. Before awarding UI or functional parity, compare the actual DS implementation to each applicable reference at a recorded viewport, zoom and scope. Repeat on a second dataset and verify exports. Keep coverage and proprietary-score equivalence separate.

## Validation

From the repository root:

```console
python docs/seo-workspace/verify.py
python docs/seo-workspace/verify.py --archive "C:/path/to/semrush"
```

The first command checks screen assignment, navigation, control and metric contracts, DS module paths, layouts and journey continuity. The optional archive run verifies the independent primary-file list, SHA-256 for each source and the six observed parameters of the Backlinks Best preset. No live queries are issued.

[inventory.js](inventory.js) is the structured baseline; [reader.js](reader.js) renders it locally. Change the inventory and its scope notes together when new evidence changes a denominator. DS runtime operations are described in the [existing tool catalogue](../TOOL_CATALOGUE.md). The shared application shell and provider-free UI acceptance tests belong to Phase 2.

[Phase 2 shared workspace and observation bundle format](PHASE_2.md)

[Phase 3 Site Audit, Dashboard and Organic Traffic Insights](PHASE_3.md)

[Phase 4 keyword discovery, saved lists and tracking campaigns](PHASE_4.md)

[Global toolkit navigation and Search Discovery](search-discovery.md) | [Interactive preview with fictional data](discovery-preview.html)
