# Phase 9 | Reviewed local search collection

**Status** Local rehearsal complete. Actual market accuracy, freshness, coverage and live response times still need evidence. Use [cases 22–26](TEST_LOG.md) on the intended PC. No separate VPS routing, account token, browser extension or scheduled search is required.

## Capture protocol

1. Create a dedicated project and open SEO Extras → Search Discovery. Use an authorized sample from a single short session. Keep the original result, screenshot, query, timestamp with offset, observed location, language, device, sign-in state and organic order privately. Check the actual region independently of the requested country. If it is unknown or different, stop and log that sample as blocked.
2. In Collect from saved Google pages choose UTF-8 HTML files from the same session, one exact query per file, up to 10 pages and 20 MB total. The first page is the initial seed. Leave files blank for one manually transcribed query. Review captures displays candidates only. It never executes page scripts or contacts Google. For larger graphs use the existing discovery CSV importer.
3. Compare every line with the original before saving. Keep only consecutive organic URLs starting at rank 1, without ads, widgets or the contents of carousels. Stop at the first uncertain position. Select the intended depth before counting results. A shorter list is partial, no measured organic URLs is failed. Neither supplies a complete ranking comparison. Correct the decoded query and related phrases in display order. Exclude autocomplete, refinements and People also ask. A missing selector cannot establish an empty block. Use Missing for unknown, Empty for confirmed empty, Failed for outage and Unsupported when unavailable by design.
4. Enter the session start with offset, effective country, stable location label, language, target and actual device. All pages share that timestamp. Use separate sessions if time or scope changes. Historical replay acknowledges observations over 24 hours old. A fresh extraction of old HTML is still historical. Sherlock relies on the analyst for origin, time and locale. File hashes identify bytes and cannot attest provenance.
5. Saving writes the established observation bundle and a linked discovery snapshot. Retain the source files separately. The snapshot stores candidates, file digests, corrected fields and accepted related rows. Open dated SERP to inspect the accepted URLs. A duplicate delivery with identical inputs and baseline reuses the saved IDs. A correction produces a separate snapshot. If interrupted between writes, resubmit the same inputs to complete the pair.
6. For a later ranking observation select the earlier session, with the same target, location, markets, language, device and requested depth. The new bundle includes prior captures up to the existing 500-capture limit. Sensor uses UTC days and the common complete panel. Discovery keeps each session separate. Include the seed and its branches together when exploring deeper. Guided mode remains the default.

## Reproduce the local checks

From the repository root with the development environment active, Node, Edge and Playwright installed, run

```powershell
$env:PYTHONPATH = (Resolve-Path src).Path
python -m pytest -q tests/test_local_capture.py
python docs/seo-workspace/rehearse.py
python docs/seo-workspace/benchmark_discovery.py
```

The [synthetic HTML](sample-google.html) contains two organic candidates, an ad, a redirect and two related links. The dated test expects a baseline on January 2, 2026 and 50% turnover on January 3 after replacing rank two. The local browser rehearsal also checks initial Tab focus, headings and overflow on 30 destinations at four widths with outside requests blocked.

## Discovery evidence

[Sample labels](sample-labels.csv) describe small synthetic graphs. The script runs automatic replay with a goal of 20 unique terms and a 10-lookup cap. Precision uses returned unique terms up to 20. Misses count relevant terms in the supplied graph. Off-topic expansions exclude the seed. A zero denominator means unavailable. Timings cover in-memory replay only.

| Seed | One-level precision | Three-level precision | Relevant missed at three | Off-topic expansions | Extra useful / extra lookups |
|---|---|---|---|---|---|
| car insurance | 1/1 | 3/3 | 1/4 | 0/2 | 2/2 |
| بیمه خودرو | 1/2 | 3/5 | 0/3 | 2/4 | 2/4 |

The English synonym vehicle cover was missed. Persian vehicle pricing and buying branches survived word overlap. These tiny samples do not establish production quality. Evaluate untouched seeds before enabling unattended expansion. To repeat, copy the CSV, supply the observed parent-child edges and one consistent binary usefulness label per seed and child. Pass its path as the script's first argument.

## Evidence to retain

Record sample ID, source, UTC offset, requested and effective market, visible location, language, device, depth requested and measured, result status, related block status, age, discrepancies by slot, corrected fields, cold/warm/reparse time and cache hits. Keep actual retrieval duration and cost separate. File preview has zero upstream requests and no provider fee. Reparse only bypasses the local parser cache. Preview tickets expire on restart or after ten newer previews. Retain only sanitized results when sharing. Do not send cookies, credentials, raw private pages or account exports.

## Developer run

The complete SR suite passed 286 tests. Two checks skipped because optional Hazm and the Chromium executable for browser QA were unavailable. The separate Edge run passed the collection flow and 120 navigation checks with no external requests. The roadmap checker passed 29 destinations, 28 actions, 43 screen assignments and three journey gates. All 25 test log links resolved.
