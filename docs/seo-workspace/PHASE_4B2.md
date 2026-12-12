# Organic Traffic Insights

Run Start SEO Studio.bat from the SR checkout. A fresh checkout needs uv and Python 3.12. Use --check to test imports. Open the loopback address printed by the launcher and choose a project, then Google sources & insights.

Use a Google desktop OAuth client file with Search Console enabled. For optional Analytics also enable Analytics Admin and Data APIs. Keep credentials outside Git. Consent runs locally and uses the existing Google connector and OS credential store. Choose the exact property. For GA4 confirm the landing origin and use the relevant web stream for multi-site properties.

Sync 1 to 90 days per request. Include an equal preceding interval for comparison. Each GSC day has separate property totals, page, query and page-query extracts. Do not sum disclosed queries to reconstruct site totals. GA4 sessions stay at landing-page level. Only Google organic sessions with compatible coverage and origin can appear beside page clicks. Provider time zones can differ.

Repeat a stopped sync to reuse successful partitions. Recent days refresh automatically. Use Refresh saved days for older corrections. Progress is process-local. Saved runs persist. Choose historical snapshots explicitly after switching properties.

Select a daily bar or set a date range and order by decline. Open a page, inspect daily query evidence, then copy terms or save to an existing list. Tracking needs a campaign in the same market. Membership does not launch a collector.

Before trusting production numbers compare a finalized sample with both provider interfaces using identical property, search type, stream, channel, dates and provider time zones. Check daily totals separately from detail coverage. Blank exports mean unavailable values, including possible suppression. Provider reconciliation requires consent and is outside the fixture tests.
