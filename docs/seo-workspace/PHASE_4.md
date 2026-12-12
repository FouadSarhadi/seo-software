# SEO workspace Phase 4

## Discover and save keywords

1. In **Keyword and competitor research**, import a project-scoped export with source type **Keywords**. Map the keyword and optional volume columns. Provide the source, observation date and locale when known. An import with no volume leaves the cell blank.
2. Open **Keyword Magic Tool**. Select a source, enter a seed and choose a match mode. Exact finds a contiguous normalized phrase. Phrase uses the normalized words in any order. Broad adds limited Persian suffix matching. Related uses overlapping words, and Questions uses question text markers. Include, exclude and volume filters apply to that source. **Keyword Magic Tool 2.0** groups by the first normalized token outside the seed. Those groups are deterministic and describe the imported corpus.
3. Use **Keyword Overview → Bulk lookup** to look up pasted terms and see which terms are missing from the chosen source. Results retain the verbatim spelling, reported volume, source run and source row. Normalized variants may match the same lookup. Their volume estimates remain on their original rows.
4. Create a market-specific **Saved Keywords** list. Save selected discovery rows or save the exact query from a dated observation. Add terms manually or import UTF-8 TXT/CSV with optional comma-separated tags. Lists support exact duplicate feedback, filtering, copy, move, remove and CSV or Excel export. Moving and copying are scoped to lists in the same project and market.

Keyword discovery works against the supplied exports. Monthly search volume, difficulty, intent scores, and prompt demand depend on the data supplied by the source. The SERP reader preserves every result slot, including repeated URLs and separate feature slots.

## Track a campaign

Create a campaign with an exact target host, engine, market, language, device, collector name and UTC start date. Open a list in that market, select terms and choose **Track selected**. An optional activation date determines when each term starts. By default, tracking starts at the campaign start date.

Position Tracking displays up to seven UTC dates ending on the chosen date. One check is expected per active term per day. Import dated SERP bundles with the existing form. The campaign matches verbatim query, collector, engine, device, language and requested market. A complete capture for the effective market takes precedence within its day. Ranking uses the best organic slot for the exact hostname. Subdomains, paid results and SERP features do not affect that rank. Rank change uses adjacent days when both have complete, ranked observations.

Each date distinguishes a missing check, a failure, an unsupported or unverified market, a partial capture and a complete result outside the observed depth. Open a cell to inspect its original observation. **Export campaign checks CSV** includes the window’s expected checks, dates, source IDs, states and ranks. Expected checks are recorded from the campaign and its memberships. Imported bundles fulfill those checks. Live scheduling and VPS collection remain part of the later collection phase.

## Verify

Run `python -m pytest tests/test_keyword_workspace.py`. The fixture exercises Persian spelling variants, scoped lookup and volume, scoped list operations, TXT/CSV import behavior, XLSX export, project isolation, case-matched target hosts, multiple slots, date and device boundaries, incomplete and fallback captures, campaign CSV and restart.
