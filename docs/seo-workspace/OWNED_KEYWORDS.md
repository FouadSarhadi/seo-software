# Explore site queries in Keyword Magic

Open the site's **Keyword Magic Tool**. Choose **Search Console keywords**. This works offline after a complete Web sync with daily property queries. If the option is missing, open Dashboard and check the project website, selected property and latest sync. A CSV with only page and query pairs cannot supply property query totals.

1. Select the saved report. The default uses up to 28 days ending on its last date. Choose 7, 28 or 56 for an exact length.
2. Enter a phrase such as **کتاب** or leave the field blank for all queries. To include a saved search or imported keyword catalog, choose it under **Compare with**. Choose **Explore site queries**.
3. Choose **Declining** for queries with fewer clicks than in the preceding equal period. Sort Click change ascending to see the largest losses first. Open **Search Console** on a row to investigate. The destination searches for the phrase, so check the exact query there.
4. Select phrases. Enter a new list name and the market you plan to target. Choose **Save selected rows**. In Saved Keywords choose **Plan entire list**. To check existing URLs, select a **Search Console pages** report and choose **Review pages**. Change any suggested URL or choose **Unassigned**, then **Create plan from list**. Select a topic in **Topics and pages** and choose **Build template** to start its brief. **Table** compares keywords and links back to each page. To follow rankings, select terms and use **Track selected** with an existing campaign in that market.

## Read the evidence

- **GSC clicks, impressions, CTR and position** come from the selected site across countries and devices. CTR uses total clicks divided by total impressions. Position is weighted by impressions. **Days seen** counts returned query dates. Missing dates do not count as zero. Click change requires every date in both periods.
- **Site only**, **Catalog only** and **Both** compare exact query text. Search and grouping use normalized spelling. **Spelling variants** keeps raw forms visible. A saved list retains the first equivalent spelling. Equivalent forms never borrow each other's measurements.
- Volume, intent, difficulty and cost come from a single matching catalog row. Multiple matching rows are marked ambiguous and leave those measures blank. A measured zero is different from a dash. The catalog's locale, device and date apply only to its own data.
- Search Console can omit queries. Their sum need not equal site totals. A later sync creates a separate source. Choose the newer report to refresh the analysis. Previous lists and plans do not change automatically.

## Verification

The [automated journey](../../tests/test_owned_keywords.py) covers Persian and Arabic spelling variants, an English control, duplicate matches, measured zero, a missing day, a property switch, isolation between projects, export, a saved list, a plan and brief, and a later mobile ranking after restart. The browser pilot exercises the report at desktop and phone widths. A separate local SQL aggregation of a saved 56-day property snapshot checked every visible query in the final 28 days. It compared clicks, impressions, weighted position, CTR, days and eligibility for change. No account data is required in CI.

## How Sherlock suggests existing pages

An optional Web report supplies up to 28 days ending on its last day, independently of the keyword catalog window. This uses all reported markets and devices. Only identical query spellings match. Each URL shows impressions and clicks from the reported query/page pairs. A unique leader by impressions is preselected. A tie or missing observation leaves the choice open. Neither case proves a new page is needed. Several URLs can legitimately appear for one phrase.

Selected phrases sharing one exact URL form one page, with at most 50 phrases. Unassigned phrases use shared results from the selected regional capture when available, recalculated after chosen URLs are removed. A saved plan is a copy. Editing or restoring it changes no live page. Filter the plan by assigned URLs, unassigned pages or question wording. The topic map shows the current page of results. Choose a keyword in Table to return to its page.

## Reference and limits

Compared saved Keyword Strategy Builder states 24 and 25 locally with scripts disabled. The reference puts the list name, context and Topics and pages / Table tabs ahead of the map and keyword rows. Sherlock uses the first phrase as the topic label and shows the actual saved hierarchy. Its filters use verifiable page assignments and wording. Commercial opportunity scores, automatic semantic topic labels and the reference's full zoomable visualization remain open. The Search Console picker is specific to Sherlock.
