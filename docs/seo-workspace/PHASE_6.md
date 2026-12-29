# Phase 6 · Backlink analysis

See [W5](W5.md) for subsequent changes to comparisons, review decisions and the graphical network. Use cases 06–08 of the [manual test log](TEST_LOG.md) with the supplied example files.

Import a dated CSV, TSV or Excel file with Source URL and Target URL. Optional columns are Anchor, Rel, Follow, Link Type, Placement, Mobile Friendly and Link Status. Use yes or no for flags. Explicit nofollow, sponsored and ugc override Follow. Best requires active, yes, text, content and mobile-friendly yes. The atlas records these constraints in family 18. Sherlock selects the first qualifying URL pair per registrable domain in lexical source then destination order. Unknown attributes stay unknown.

Each report uses one selected project source. URL pairs are canonicalized and deduplicated separately from anchor evidence. The offline public suffix list groups subdomains. Same-domain links are excluded. All includes reported historical rows. Domain overlap excludes explicit lost, removed and inactive statuses. Absence from the selected sample cannot establish loss. First and last sightings are the minimum and maximum positive observation dates across available project samples for the exact URL pair. These are not acquisition dates.

A crawl records observed outbound links from the final page URL. Earlier snapshots may have no anchor metadata. A crawl cannot demonstrate broad competitor coverage. Network is a directed domain-pair table. Indexed pages lists destination URLs and makes no Google index claim. No authority or toxicity score is inferred.

Audit and prospect decisions are separate tasks keyed by project, target domain, workflow and referring domain. Repeated observations retain the same task. Contacted and Acquired are manual records. The software sends no outreach and submits no disavow requests.

Run tests/test_studio_links.py for the import, direction, grouping, preset, overlap and decision tests.
