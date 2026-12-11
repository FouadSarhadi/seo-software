# SEO workspace Phase 2

Open **SEO workspace** from the local workbench sidebar. The sidebar follows the most complete reference variant from the [Phase 1 atlas](index.html). Dashboard and Site Audit link to the original audit runs. Keyword Overview and Position Tracking share a report reader for imported observations. The tracking view inspects dated observations from an import. Campaign scheduling and cross-date calculations belong to Phase 4. Other report destinations show a setup state or hand off to an existing tool.

The report uses a project, source bundle and dated observation as its scope. The URL stores the type and text filters, sort, page, tab and selected evidence. **Export filtered CSV** exports every matching row in the selected sort order. The table paginates that same set. Switching project opens the same report in the new project and resets source-specific selections.

## Local collector handoff

Upload a UTF-8 JSON file of at most 5 MB through Keyword Overview. Version 1 accepts SERP captures via `ObservationBundle` in `seo_analysis.research.observation_bundle`. Future observation types can version their contracts separately. The project comes from the workbench selection and scopes the saved run.

| Record | Fields and meaning |
|---|---|
| Bundle | `schema_version: 1`, `kind: "serp"`, `collector`, `collector_version`, `source_run_id`, `target`, `captures_sha256`, and `captures`. Use a stable collector name and source run ID across retries. |
| Capture | `id`, original `query`, `engine`, optional `language`, `device`, `requested_market`, `effective_market`, zoned `observed_at`, `status`, measured `depth`, optional `reason`, and `results`. Use two-letter uppercase country codes or `WORLDWIDE`. Use JSON null for an unknown effective market. |
| Result | `id`, `kind` (organic, feature, paid), `rank` within that kind, `url`, optional `title` and optional plain-text `evidence` reference. Result IDs and slots are unique within the capture. A repeated URL at two ranks is preserved. |

A completed result set may be empty. Failed or unsupported observations carry a reason, zero depth and no result rows. Partial observations retain available measured rows and a reason. Monthly volume is unavailable from a SERP capture. The reader retains the exact query and derives a separately versioned comparison key using DS normalization.

Generate the manifest with the same wire-format defaults as the reader:

```python
from pathlib import Path
from seo_analysis.research.observation_bundle import Capture, ObservationBundle, payload_digest

capture = Capture(
    id="desktop-1", query="اتوماسیون اداری", engine="Google", language="fa",
    device="desktop", requested_market="IR", effective_market=None,
    observed_at="2026-12-11T10:30:00+03:30", status="complete", depth=10,
    results=[{"id": "organic-1", "kind": "organic", "rank": 1,
              "url": "https://example.test/", "title": "نمونه", "evidence": "fixture row 1"}],
)
bundle = ObservationBundle(
    schema_version=1, kind="serp", collector="Local fixture", collector_version="1",
    source_run_id="fixture-1", target="example.test",
    captures=[capture], captures_sha256=payload_digest([capture]),
)
Path("fixture-bundle.json").write_text(bundle.model_dump_json(indent=2), encoding="utf-8")
```

`payload_digest` hashes the UTF-8 compact JSON array of validated capture objects with sorted keys and Unicode preserved. Timestamps use Pydantic's JSON representation. A matching reimport reuses the original project run. Reusing the same project, collector and source run ID with different content returns an error. Imported bundles participate in normal workspace run history and removal.

## Verify

Run `python -m pytest tests/test_seo_reports.py`. The fixtures cover two projects, two markets, multiple devices, repeated URLs, a result feature, empty/failed/unsupported observations, filtering and pagination, export, evidence return, checksum and identity conflicts, restart, and an older audit route. No collector credentials are required.
