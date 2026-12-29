# Phase 8 - Offline release rehearsal

See [W8D](W8D.md) for offline prediction checks. See [W7](W7.md) for custom panels, turnover alerts and prompt comparisons. Run [cases 18-21](TEST_LOG.md) in a disposable project. The samples are synthetic. Phase 9 remains the live validation gate.

From the repository root with the development environment active, Node, Playwright and Edge installed, run

```powershell
$env:PYTHONPATH = (Resolve-Path src).Path
python -m pytest -q tests/test_panels.py tests/test_studio.py
python docs/seo-workspace/verify.py
python docs/seo-workspace/check_roadmap.py
python docs/seo-workspace/probe_traffic.py
python docs/seo-workspace/rehearse.py
```

The SR rehearsal imported the answer fixture and opened 30 destinations at 1440, 1280, 390 and 640 CSS pixels. All 120 loads returned 200 with a heading and initial Tab focus. No page overflow, main-content workbench links, page errors or external requests were detected. The 640 check measures narrow layout only.

## Interpretation

- AI Sources counts literal brand matches per sampled answer independently of cited domains. Two links to atlas.test in one answer yielded one of three answers as expected. Keep uncited answers in the denominator. This is imported evidence only. Backlink summaries remain under Backlinks.
- Sensor uses the latest eligible observation per term per UTC day within a single scope and snapshot. Compare only terms present across eligible days. Compare consecutive observed days without filling gaps. Average the percentage of changed organic slots per term over the union of occupied positions. The fixture reproduced two changed slots out of three. A missing baseline stays blank.
- Domain Rank sums reciprocal best positions per domain across the same panel. Exact ties share rank. The sample reproduced 1 and 0.5. Compare panel fingerprints before interpreting changes. Both formulas describe local observations and cannot establish market-wide rankings.
- Saved views pin a snapshot and applied filters in the originating report. Manual and scheduled CSV bytes matched for the three new data reports and six competitive reports. Restart retained filters. An archived input produced an error and retained the previous file. Daily and weekly jobs check every 30 seconds in a running Sherlock. They do not collect fresh data. Protect the local export folder as it may contain answer text.

## Open checks

The [unresolved atlas controls](UNRESOLVED.md) require interaction evidence. Route checks cover navigation only. Complete the manual keyboard and user journeys, reference-machine performance benchmark and live source checks before claiming release readiness. SEOquake remains an external guide link.
