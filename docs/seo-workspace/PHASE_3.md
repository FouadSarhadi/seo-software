# SEO workspace Phase 3

Open **SEO workspace** to see the latest audit for the selected project. The Dashboard and **Site Audit** show the run date, target, status, recorded findings and coverage. An issue name opens its finding and review form. Its affected URL count opens the audit page table filtered to that rule. Use **Download CSV** on that table to export the same scope, including the run and filter metadata.

In **Site Audit**, choose an earlier run or open **Thematic reports** to see related rules and run checks against the saved snapshot. **Progress** shows up to 12 recent runs for the same saved input and crawl mode. Its counts describe each run's observed pages. **Compare the two latest measured runs** opens the existing comparison with those runs selected. A page omitted by a capped follow-up remains unassessed in the comparison.

**Organic Traffic Insights** uses the current project's saved Search Console and GA4 datasets. Select a Search Console landing page to inspect source rows that explicitly contain both that URL and a query. GA4 sessions and key events stay at landing-page level. The workbench's existing Search and Traffic page manages connections and source selection there.

## Verify locally

Run `python -m pytest tests/test_seo_audit_workspace.py`. The fixtures run a local crawl with an HTTP 404, record a review, reconcile UI and CSV, and compare a fixed page with a page omitted by the follow-up cap. A second fixture imports Search Console and GA4 exports and checks source-row navigation and project isolation.
