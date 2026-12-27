# W8D · Offline prediction checks

SR local review · 27 December 2026 · following 16ca50e

## Match two exports before validation

Open Data providers and select Match forecasts to outcomes. Use [forecast examples](w8d-forecasts.csv) and [outcome examples](w8d-outcomes.csv) or download the empty templates. Limit each UTF-8 CSV to 5 MB and 10,000 records. Use anonymous identifiers. Confirm permission and source independence before import. Different labels cannot prove that a provider did not reuse the same underlying data.

The two files must share one metric. Each pair must agree on market, segment, entity, item, inclusive start and end. Changing even one day produces separate unmatched records. There is no nearest-date fallback. The segment must distinguish locale, device, geography, time zone, measurement definition and other relevant dimensions. Freeze one model version, feature version, feature source and independent outcome source per check. Keep a versioned definition of how each field was collected, aggregated and made available. Only the version identifier is stored in the forecast template. Cutoff is the latest day whose features were available, not the date an export was generated.

### Feature definitions for local evaluation

These initial definitions specify candidate inputs for separate checks. No model is trained here. Change the feature version if any scope, transformation, time boundary or data source changes.

| Version | Metric and unit | Features available by cutoff | Independent outcome requirement |
|---|---|---|---|
| demand-v1 | search_volume per query and market window | Count distinct dated observations by surface and include missing-surface flags. Hold out entire topic families. | Comparable search counts or independently supplied ranges for the exact window. Never scale GSC impressions into demand. |
| rank-v1 | top10 per target and query | Prior best observed organic position and verified observation depth. Hold out whole domains. | A complete top ten on the declared engine, locale and device. Exclude incomplete captures. |
| clicks-v1 | gsc_clicks per property and page | Prior complete equal-duration clicks and impressions at a single aggregation level. Hold out properties. | Confirmed Search Console page totals at the same grain and dates. |
| sessions-v1 | ga4_sessions per property and landing page | Prior equal-duration organic landing sessions with one channel definition. Hold out properties. | Independently frozen Analytics session totals using the same property time zone and channel. |
| links-v1 | link_retained per observed pair | Age since first sighting and number of successful prior sightings. Hold out target domains. | Confirmed retention or explicit verified removal. A missing crawl is unknown. |
| domains-v1 | referring_domains per target | Distinct referring domains from the previous comparable snapshot with source coverage recorded. | An independently verified count with the same deduplication policy. |
| answer-v1 | ai_mention or ai_citation per prompt, separately | Prior count of successful responses and corresponding event rate for a fixed platform, version and language. Hold out prompt families. | Explicit observed events on successful answers. Keep mentions separate from citations. |

For forecasting, keep the entity in one split. Issue each forecast after earlier splits finish and before its own window. Require a common duration and forecast horizon. Mismatched or missing outcomes remain in Export all windows. Distance for search demand is the minimum absolute distance from the forecast to the closed range. For 120 against 80 to 100 it is 20. A prediction inside the interval has zero minimum distance. Its true error is unknown. Do not score a midpoint as measured demand.

Download exact outcomes includes only matched records with equal minimum and maximum. The file feeds Check prediction accuracy below. Keep the full window export alongside it for feature provenance, missingness and any selection bias. The exact export uses the original validation columns and excludes the range-only rows. The demo has only a single exact training observation, so it cannot establish performance.

## Verify a forecast

From Data providers, choose Check prediction accuracy and upload [the synthetic sample](w8d-check.csv). The app stores a normalized copy of the rows with the report in the selected project. Reordering identical rows reopens the same check. Export accuracy CSV gives one row per segment and evaluation split. No provider requests are made and the report cannot turn on estimates.

The two training outcomes are 10 and 30, so the reference median is 20. Validation predicts 37 against 40. Its error is 3 compared with a baseline error of 20. The test predictions of 32 and 44 have signed errors +2 and −6 against 30 and 50. Their mean absolute error is 4 and bias is −2. The baseline misses by 10 and 30, averaging 20 on the identical two records. One interval covers its outcome. The measured zero without a prediction counts as an abstention and stays out of both error calculations. The sample is deliberately insufficient.

## Prepare comparable inputs

Use the downloadable headings. One model version per UTF-8 CSV, no more than 5 MB, 10,000 observations or 200 metric, market, segment and source combinations. Use pseudonymous IDs and no credentials. Use the same source label for comparable outcomes across splits. Segment should capture distinctions such as device, language, season or model platform that matter for that metric.

- **Entity** identifies the independent unit, usually a domain or property. Item identifies a query, page or prompt. Never split one entity across sets. Repeated outcomes for the same metric, market, entity and item need non-overlapping inclusive windows.
- **Split** is train, validation or test. Train supplies the baseline and leaves prediction empty. Validation checks a candidate and test checks later unseen cases. Issue every prediction before its observation window. Each later split must begin forecasting after all earlier outcomes finish. Use YYYY-MM-DD. Do not tune on test results.
- **Counts** are nonnegative integers for actual search_volume, gsc_clicks, ga4_sessions and referring_domains. Forecasts may be fractional. Search Console impressions do not measure market searches. Clicks and sessions have different definitions. Align properties, channels, time zones and dates independently.
- **Binary events** use 0 or 1 for top10, link_retained, ai_mention or ai_citation. Supply a probability between 0 and 1. A missing crawl, unobserved rank or failed answer cannot establish a negative outcome. Top-ten probability is not vendor keyword difficulty. Link retention is not authority.
- **Bounds** are optional prediction intervals. Supply both values or neither. The report counts outcomes inside supplied intervals. This is empirical coverage only. It does not infer a confidence level or convert a vendor demand range into an exact label.

## Interpreting the check

The count baseline uses each segment’s training median. Binary events use the training event rate and mean squared probability error (Brier score). The probability table compares mean forecast against observed rate within five bins. Largest misses expose up to five nonzero residuals per evaluation split.

The initial screening rule flags fewer than 30 measurements or three entities per split, absent training outcomes, missing binary classes, different observation durations or forecast lead times, abstentions and performance no better than the baseline. These are conservative engineering checks, not proof of statistical power. Even a passing result requires manual review. Actual source independence, consent, population representativeness, seasonality, multiple testing and leakage in the upstream model remain external checks.

## Roadmap and evidence

The validator and report cover the local evaluation workflow in 8.11–8.12. No independent historical dataset established the effectiveness of a live demand, ranking, traffic, authority or AI model. The app evaluates supplied forecasts. It does not train or publish production models. Stages 8.5–8.7, 8.9 and live 8.10 remain open.

All four outstanding saved HTML references matched their archive hashes. Bulk screens 20 and 23 used the same mixed Persian and English input with a missing term. Screen 21 showed local groups. Screen 26 opened an empty project list. The two saved Keyword Magic 2.0 pages lack much of their styling. These browser fixtures complete 43 paired states, without demonstrating equivalence. Keep the original score at 58.47917 across 25 families. The 144 unresolved labels remain unchanged.

Run tests/test_reliability.py and tests/test_studio_providers.py. See [manual cases 66–70](TEST_LOG.md). The local entry and setup work can proceed without real forecast data.
