# Sherlock Site Audit

Open SEO > Site Audit for the project table. Set up a website or sitemap crawl, choose a positive page count and depth (0–10), and enable link discovery if needed. Local addresses require explicit opt-in on every run. Jobs share one worker with the existing audit tools. The queue is process-local and limited to ten active or waiting jobs, one per Sherlock project. Cancellation is cooperative. Retry starts a fresh crawl.

Open the dated report and choose Issues or Themes, then an affected URL. Review decisions use the existing project, rule and requested URL identity. The evidence fingerprint flags changes to the page's existing review fields. A decision does not remove a finding. Local health measures observed pages without findings and is not a Semrush score.

Compare crawls uses earlier checked snapshots of the same project, source and kind. Check the two scopes before drawing conclusions. Each row compares a rule and requested URL. A page outside either crawl is unassessed. Failed fetches and truncated responses cannot prove that a missing page-level finding was fixed. A cancelled run without checks cannot serve as a baseline. Content overlap is a review candidate, not proof of duplication.

The URL detail shows the latest project observations for the exact URL independently of the selected crawl. Google checks are opt-in. URL Inspection uses the connected GSC property. PageSpeed submits the public URL for a mobile lab test. Retrieval, Google crawl and Sherlock crawl timestamps have separate meanings.

Run tests/test_studio_audit.py for the local HTTP journey, scoped reviews, capped reruns, fixture inspection, queue conflict and cancellation. Live Google measurements require separate verification.
