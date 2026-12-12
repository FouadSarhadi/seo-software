# Studio 4B1 | Projects and Search Console dashboard

Start the installed SR checkout with `seo-studio` and open http://127.0.0.1:8766/. Create a project, then open Dashboard. The toolbar reserves other toolkit identities. Only SEO is active. Projects is the portfolio. Report actions live on the individual report.

## Try the offline sample

1. Under Import Google Search Console data enter `sc-domain:example.test`, 2026-01-01 through 2026-01-28.
2. Select both [example-chart.csv](example-chart.csv) and [example-pages.csv](example-pages.csv) in the same file picker. The sample is fictional. It includes a Persian URL.
3. Expect 207 clicks over 27 observed days. January 8 is missing. Select a metric to change the chart. Open daily values to check the raw numbers. Select January 22–28 for a comparison against the preceding complete week.
4. Filter the Pages table, choose columns and order, then export all filtered rows or just checked rows. Use Next and Previous to retain selection across pages. Reapplying a filter clears selection. Expand a URL to inspect its source rows. The snapshot, date range, column and sort state are carried by the report URL.

## Import contract

Use one or two UTF-8 comma-delimited files with English headers and at most 100,000 rows each within a shared 20 MB upload limit. Daily property data requires Date, Clicks, Impressions. Page data requires Page (or Top pages), Clicks, Impressions. Both accept optional Position or Average position, and ignore supplied CTR. Date is optional for pages. Use ISO dates. Provide the same property, filters and period for both files. The property is operator-supplied. The importer cannot authenticate it or infer omitted filters.

Importing identical files again reopens the same run. Full-period page data is hidden for narrower windows. Pages are aggregated separately, never used to reconstruct the daily property series. Missing values remain unknown. A legacy dataset may only provide a breakdown or an incomplete sample. For reliable headlines import the daily series. Select a previous snapshot explicitly for history. Invalid imports do not replace saved runs.

This phase stores snapshots and project/target identity mappings locally. Existing project links still use names. Live property binding, incremental Google sync, full GA4 comparison, durable background operations, and native replacement of supporting workbench screens remain later work. Only saved GSC data is used in the new trend. No competitor metrics are inferred from it.
