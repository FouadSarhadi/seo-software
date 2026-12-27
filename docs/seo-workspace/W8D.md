# W8D · Offline prediction checks

SR local review · 27 December 2026 · following 16ca50e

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
