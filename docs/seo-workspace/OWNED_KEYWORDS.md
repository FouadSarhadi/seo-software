# Explore site queries in Keyword Magic

Open the site's **Keyword Magic Tool**. Choose **Search Console keywords**. This works offline after a complete Web sync with daily property queries. If the option is missing, open Dashboard and check the project website, selected property and latest sync. A CSV with only page and query pairs cannot supply property query totals.

1. Select the saved report. The default uses up to 28 days ending on its last date. Choose 7, 28 or 56 for an exact length.
2. Enter a phrase such as **کتاب** or leave the field blank for all queries. To include a saved search or imported keyword catalog, choose it under **Compare with**. Choose **Explore site queries**.
3. Choose **Declining** for queries with fewer clicks than in the preceding equal period. Sort Click change ascending to see the largest losses first. Open **Search Console** on a row to investigate. The destination searches for the phrase, so check the exact query there.
4. Select phrases. Enter a new list name and the market you plan to target. Choose **Save selected rows**. In Saved Keywords choose **Plan entire list**. Open a planned page to start its brief. To follow rankings, select terms and use **Track selected** with an existing campaign in that market.

## Read the evidence

- **GSC clicks, impressions, CTR and position** come from the selected site across countries and devices. CTR uses total clicks divided by total impressions. Position is weighted by impressions. **Days seen** counts returned query dates. Missing dates do not count as zero. Click change requires every date in both periods.
- **Site only**, **Catalog only** and **Both** compare exact query text. Search and grouping use normalized spelling. **Spelling variants** keeps raw forms visible. A saved list retains the first equivalent spelling. Equivalent forms never borrow each other's measurements.
- Volume, intent, difficulty and cost come from a single matching catalog row. Multiple matching rows are marked ambiguous and leave those measures blank. A measured zero is different from a dash. The catalog's locale, device and date apply only to its own data.
- Search Console can omit queries. Their sum need not equal site totals. A later sync creates a separate source. Choose the newer report to refresh the analysis. Previous lists and plans do not change automatically.

## Verification

The [automated journey](../../tests/test_owned_keywords.py) covers Persian and Arabic spelling variants, an English control, duplicate matches, measured zero, a missing day, a property switch, isolation between projects, export, a saved list, a plan and brief, and a later mobile ranking after restart. The browser pilot exercises the report at desktop and phone widths. A separate local SQL aggregation of a saved 56-day property snapshot checked every visible query in the final 28 days. It compared clicks, impressions, weighted position, CTR, days and eligibility for change. No account data is required in CI.
