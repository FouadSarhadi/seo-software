# Google refresh in Sherlock

## SR2 · History and dates

Choose a manual Search Console range of up to 24 calendar months. [Google describes a 16-month window](https://developers.google.com/search/blog/2018/01/introducing-new-search-console). Sherlock looks for successful saved daily runs for the same project, property and dimensions outside that window, even during forced refresh. Keep local project history. Missing older days leave partial coverage. A date selector cannot recover days never saved. Routine refresh still covers 56 days. GA4 accepts up to 90 days per request.

Collect keywords uses up to the last 28 days of its eligible saved Web snapshot. Clicks and impressions share the displayed Pacific dates. A collection's UTC timestamp records when the research ran.

29 December 2026. Available on SR. [First connection](OWNER_REVIEW.md) remains the owner entry point.

## What happens

Connect a property and run a manual sync. On Dashboard open Search Console settings, then Updates. GA4 has a separate panel in Organic Traffic Insights under Connections & daily sync. Choose Off, Daily or Weekly and save. No schedule exists by default. Practice does not start Google updates.

A successful sync for this property must exist. Search Console must cover a project website. For GA4, confirm a matching landing origin, stream if applicable, and session scope. The enabled plan keeps the original GA4 choices even after another manual sync. Save the settings again to adopt a different scope. Disconnecting or choosing a property clears that service's schedule.

- The next update is due one or seven UTC dates after enabling. Sherlock checks when launched and once a minute while open. A missed series runs once for the current period. The project is locked against overlapping updates, including in another process. A busy project is deferred. No operating-system task or external service is installed.
- Each update covers 56 days ending four UTC calendar dates before today. This gives two 28-day periods with a conservative delay. GSC dates are Pacific dates. GA4 uses its property's reporting time zone. They remain separate.
- A GSC day has four extracts covering property totals, pages, queries and page-query pairs. A GA4 day has one for landing pages. With an empty cache a 56-day GSC update can request 224 extracts, plus pagination. Normally only new or incomplete days are fetched. Refresh saved days deliberately repeats the chosen window. An extract may require more than one request.
- Stopping takes effect between extracts. Retry reuses successful daily requests. A missing property day is retried and excluded from complete comparisons. Empty query groups can be legitimate. Changed, partial or failed daily evidence is never silently replaced by an older successful reading. A failed run leaves the previous report intact. A partial report can be inspected separately.
- The panel shows five recent attempts. The local index retains up to 30 receipts per service and project. Snapshot and daily evidence retention is separate. Only public scope, timing, counts, result references and short status messages are recorded in receipts. OAuth inputs and tokens stay outside them. After a crash the next launch recognizes an abandoned update. Resume is explicit.

## Checks and boundaries

[Google's Search Analytics extraction guide](https://developers.google.com/webmaster-tools/v1/how-tos/all-your-data) describes the reporting delay, daily requests, limited rows and differences between property totals and query detail. [GSC usage limits](https://developers.google.com/webmaster-tools/limits) explain the higher load of page and query detail. [GA4 Data API quotas](https://developers.google.com/analytics/devguides/reporting/data/v1/quotas) describe property and project limits. Reviewed on 29 December 2026. These existing connectors require the user's account. There is no paid fallback. A daily or weekly setting does consume the account's API quota.

[Refresh tests](../../tests/test_source_refresh.py) simulate an unavailable day, a damaged cached partition, interrupted work, a second process, scope changes, quota-safe catch-up and a completion during report assembly. [Browser pilot](rehearse.cjs) uses a temporary project and fake Google responses. A separate live check on 29 December confirmed the selected project website and read all seven requested days of final Web property totals through the stored read-only connection. The check did not save a report or enable refresh. The later authorized sync below supersedes that check. Live GA4, service limits and unattended operation remain unverified.

## First live reconciliation

On 29 December 2026 Sherlock saved a complete Web search report for one authorized URL-prefix property. The 56 Pacific dates span 31 October to 25 December inclusive. There were four successful extracts per day, covering property totals, pages, queries and page-query pairs. Automatic refresh remained off.

For independent verification, request each 28-day window directly from Google with no dimensions, final data and no country or device filters. Use byProperty aggregation for the totals. Use byPage aggregation with an exact page filter and then with both an exact page and exact query filter. Compare clicks, impressions, percentage CTR and average position at full precision, allowing floating-point rounding. Do not sum page or query rows into the property total.

All six direct requests agreed with the saved report. Checked the snapshot digest, partition identities and uniqueness of each daily key. The actual Dashboard and Organic Traffic Insights routes opened the saved result and showed the sampled loss. These checks compare independent API request shapes against the same underlying source. They do not establish why performance changed. Private values and identifiers stay outside this repository.
