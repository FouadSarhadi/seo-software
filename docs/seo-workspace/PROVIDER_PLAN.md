# Provider strategy and position comparison

## SR2 · Project relevance

Open **Data providers → Collect keywords → Business profile**. Describe the product and audience. Saved audit headings, query vocabulary and the description inform suggested topics. The English and Persian dictionaries cover a few industries. Phrases sharing a leading landing page with at least two direct matches need further topical or page evidence. Up to 75 additional candidates appear with a review label and a ranking penalty.

Use **Teach Sherlock** to save a rating. Exact ratings carry the most weight. Shared words and concepts outside the seed transfer a smaller adjustment to related phrases. Description overlap can add up to six points. Reopening a collection applies current ratings locally. Use **Forget** to remove one or clear the description to reset that field. This affects Collect keywords ordering. It does not edit measured data or train an external model.

**Source groups** counts independent autocomplete providers. Google surfaces together count once. Bing can add another. Zero is possible for site-only evidence. Read the dates in both metric headings. See [Google refresh](GOOGLE_REFRESH.md).

Open **Content & publisher research** from Connections or its own tab. Select sources before Research and save. Google News and Crossref sample coverage, Open Library finds books, Stack Exchange samples a chosen community and Wikimedia reports monthly views for a matched article. Check article identity and language before using readership. Publisher counts refer only to this sample. Reopening a saved report does not send another search. Unavailable services can be retried separately. Only use public topics.

## Topic research from Collect keywords

Choose **Products and buying** for software selection, **Questions and learning** for explanatory content or **All intents** for broad discovery. Automatic mode uses a commercial weighting when at least three related site queries show buying, comparison or product terms. Prefer or downrank comma-separated phrases. The rules are bilingual heuristics and can misclassify brands. Neither site impressions nor source agreement measures global demand.

Saved GSC phrases join the main ranking by exact text. The strongest landing page is the one with the most observed impressions for that query. Page counts indicate overlap, not a diagnosis of cannibalization. Clicks and impressions never use the sum of query-page pairs. Current exports include intent, leading URL and page count. Older reports are ranked in memory. Run a new collection to regenerate their Keyword Magic lists. Up to 500 rows display and up to 2,000 eligible terms enter Keyword Magic.

Optional local sources include the latest five matching project keyword and Bing/Yandex imports. They contribute wording only. Google News is opt-in for publisher research. Its default edition can differ from the seed language. Headlines are excluded from query metrics.

### Follow Google related searches

Reload the unpacked Sherlock extension after updating to 1.2. Open a saved report and expand **Follow Google related searches**. Enable one receiver. Open the topic on Google and click the extension on each relevant results page, including the first. Follow a useful People also search for link and repeat. A matching open mini overview takes precedence. Close it when collecting into this report.

Choose **Analyze saved searches and site queries**. This builds a separate report. Sherlock traverses saved parent-child relationships up to four edges deep and 500 distinct related phrases, skipping loops and avoiding expansion of likely login and organization branches. It considers up to 200 recent project captures and discovery files. Unverified browser location is usable for discovery only. Domains count appearances across connected saved observations, not rank or market share. No background Google searches are triggered by replay.

## Collect keywords

Open Data providers → Collect keywords. Use a public topic such as olive oil or اتوماسیون اداری. Language is optional. Enter en or fa only to request a language hint. Leave country blank to omit the explicit country hint. A blank hint cannot remove localization from the network or service. Never infer residence from language, IP or a search property. Keep the observed scope of imported metrics.

Click Collect and save once. Selected feeds receive the seed. Up to two optional question prompts and three distinct autocomplete branches are tried. Crossref only receives the initial topic. Terms must contain the significant seed tokens. Spelling folds support discovery only. Each run retains the attempted searches, failures, spellings and source labels. Reopening the report is local.

Google web, YouTube, image and shopping suggestions use the same unofficial autocomplete endpoint with different requested surfaces. A surface hint may be ignored. They count as one family. Agreement is a discovery heuristic, not an independent sample or demand estimate. Crossref titles are reference material. They do not drive expansion or enter Keyword Magic on their own.

Search Console comparison uses the latest eligible saved complete Web report matching the project, up to 28 days. Check its displayed dates. Only identical query strings receive site clicks and impressions. Additional private terms appear in the main ranking and never seed external expansion. CSV and Excel include all local rows. Treat downloads as private. A missing observation is not zero.

### Evidence gates before further report development

1. Retest several broad and narrow topics over different dates. Measure duplicate and off-topic rates in a reviewed sample. Add persisted change comparisons before describing historical trends.
2. Compare actual Google Ads or other dated demand exports against identical query and scope pairs. Test Persian coverage without assuming an Iranian connection. Leave unsupported volume, CPC and difficulty blank.
3. Compare dated browser observations against query, device, language and location. Require explicit confirmation of browser scope before using a capture for position history. Do not count multiple autocomplete surfaces as separate search engines.
4. Evaluate organic ranking, backlink and competitor coverage separately. Account-backed feeds need authorized access and confirmed quotas. No new paid dependency is enabled.

The catalogue below describes earlier provider capabilities. The collection workflow is the current source-first priority.

## Data providers on SR2

Start with **Connections**. Choose Search Console for queries and clicks or Analytics for visits and engagement. Configured means a property is saved. Check the report date before relying on it. Opening the provider page makes no provider calls.

- **Import data** accepts keyword exports, Bing or Yandex aggregate query files and saved SerpApi results. Choose the original provider and reporting scope. Use Keyword Magic → Fill missing metrics for an existing catalog. A provider label alone does not enable API access.
- **Public data** retrieves selected Google Search incidents, the closest Wayback capture or DNS record counts. Enter a public domain only for site checks. No URL path, account or Google token is needed. Reopen a saved result without requesting it again.
- **Forecast checks** contains the existing offline comparison tools.
- **Keyword Magic → Choose sources and preview suggestions** now offers Google autocomplete, Wikidata and Stack Exchange Webmasters. The autocomplete endpoint is unofficial and may change. The other two are optional reference titles, never preselected on their own. They are not monthly demand or verified Google questions.

### Source priorities and report wiring

The [provider inventory including the 127 catalogue entries and Crossref](PROVIDER_INVENTORY.csv) records one row per catalogue entry, including grouped sources. Its URLs are research leads, not certification. Priorities reflect expected incremental value and achievable access. Within a tier the list is alphabetical. 1 covers current workflows and gaps in their access, 2 prioritizes regional, first-party and open-data pilots, 3 holds alternatives for evaluation, 4 separates write actions.

| Order | Evidence and destination | Implementation and acceptance |
|---|---|---|
| 1 | GSC, GA4 → Dashboard, Organic Traffic Insights | Existing project connections. Keep clicks and sessions separate. Require matching property, dates and dimensions before joining landing pages. |
| 2 | Google Ads, Trends, Iranian and commercial suite exports → Keyword Magic | Existing keyword importer now available centrally. Verify Persian encodings, original country, month, device and currency. Separate relative interest, ad competition and organic difficulty. Request real sample headers before claiming native support. |
| 3 | Bing and Yandex → Organic Traffic Insights | CSV analysis available in Import data. Next add engine-specific filters, then read-only API sync with owner credentials. Require matching scope and disjoint periods for trends. Never add engine counts to GSC. |
| 4 | Google incidents → Dashboard traffic graph | Public snapshots ready. Next match time intervals to the report timezone and annotate overlapping dates. Missing end dates remain uncertain. Never infer causality. |
| 5 | Wayback and Google DNS → Site Audit | Snapshot evidence ready. Next show dated observations alongside the matching hostname. No health penalty. Wayback availability is not the full CDX index. |
| 6 | Regional SERPs → Position Tracking | Compare fixed Persian and English seeds with dated user observations by engine, market and device. Reject mismatched runs. Only add a commercial feed after confirming terms, costs and incremental coverage. |
| 7 | Public link graphs → Backlinks | Pilot a bounded local extract. Count distinct referring hosts, retain release date and coverage, distinguish host edges from page links. Tranco returned HTTP 404 during the trial. |
| 8 | Additional suites and specialist tools | Test against the same fixtures before adding another credential flow. Defer paid collection, submissions and unrelated tools. |

**Query CSV contract.** Use a single domain, source, date range and scope with Query, Clicks and Impressions as headers. Aggregate before export and keep query text intact. UTF-8 CSV, semicolon and tab separators are accepted. Duplicate queries, invalid counts, future dates and empty impression totals are rejected. The summary uses total clicks divided by total impressions. Review flags require the upper 95% Wilson bound to fall below the overall file CTR. This is a descriptive screen affected by position, brand and intent. It is not a significance test against an independent control. All rows are saved locally and up to 100 are displayed.

References include [Google Search Status](https://developers.google.com/search/help/status-dashboard), [Google DNS](https://developers.google.com/speed/public-dns/docs/doh/json), [Stack Exchange search](https://api.stackexchange.com/docs/search/advanced), [Wikidata access](https://www.wikidata.org/wiki/Wikidata:Data_access) and [Bing query statistics](https://learn.microsoft.com/en-us/dotnet/api/microsoft.bing.webmaster.api.interfaces.querystats?view=bing-webmaster-dotnet).

## Keyword Magic connections on SR2

The regular project offers a direct New research search. On explicit submission, Sherlock sends the seed and applicable locale hints to the checked sources. No site history, credentials from GSC or project name go to these services. A public feed can be unavailable, silently use another locale or overlap another feed. Provider coverage is evidence of wording only.

| Connection | Activation and limits |
|---|---|
| Bing, DuckDuckGo, Yahoo, Qwant | Enabled in New research by default. Public autocomplete feeds. Responses verified for a Persian topic and an English topic. Each feed is independently optional. A failed source is labelled unavailable. |
| Yandex, [Datamuse](https://www.datamuse.com/api/) | Optional suggestions. Yandex was useful on an English seed and empty on the Persian test. Datamuse is English-only here. Optional local SHERLOCK_DATAMUSE_KEY if required. |
| Wikipedia and Wikidata | Optional Wikimedia reference material. Never preselect a reference-only term. |
| Google in the browser | Click the local helper after inspecting a Google results page. Save visible questions, related searches, an answer with citations when present and organic links. Location and completeness are unverified. No automatic Google crawling. |
| [SerpApi account](https://serpapi.com/account-api) and [Google questions](https://serpapi.com/google-related-questions-api) | Optional live questions and related results. The option appears only with a local SHERLOCK_SERPAPI_KEY. It starts unchecked. A cache miss checks for the free plan with a positive search allowance and no extra credits before a single search. Synthetic checks only. Never put a key in exports or source control. |
| [Google Ads keyword metrics](https://developers.google.com/google-ads/api/docs/keyword-planning/generate-historical-metrics), [Google Trends](https://support.google.com/trends/answer/4365538?hl=en), DataForSEO Labs, Brave, SerpApi | Import supported keyword files or selected JSON fields locally. Trends TOP and RISING values stay relative. For complete dated search observations use Data providers. |
| [Keywordchi](https://keywordchi.com/mcp-guide), JetSEO and compatible vendor exports | Persian and English spreadsheet headers are supported. Keywordchi’s published guide requires an account and distinguishes paid volume lookups. No credentials configured for direct access. Test a real export before assuming its column names match. |

Autocomplete caches successful results in a bounded process cache, keyed by source, exact seed, requested locale and 15-minute time bucket. The app sends one query to each chosen feed on a miss. Commercial keys and outside data are never required for opening local reports. The earlier prioritization below is historical.


This supplements the [remaining roadmap](REMAINING_ROADMAP.md). The starting point was Dot’s SudoMedia provider brief. The priorities below reflect the value of the data for Persian SEO, the reliability of the observations and the cost of mistakes. Vendor allowances are leads to recheck at activation. They do not measure an account’s remaining balance.

## What works in this release

1. In a practice project, open **Data providers** in the top bar. The page shows the project's Google connection configuration, local tools and saved imports. A configured connection still needs a successful live check.
2. Use [the fictional Persian sample](example-serpapi.json), target **example.test**, country **IR**, language **fa** and device **mobile**. Confirm that these match the sample. Importing uses no provider requests. Never include API keys, session links or private queries.
3. Choose **Position Changes**. January 2 includes two keywords. Only خرید خودرو was measured on both dates. Its best organic result rose from 2 to 1. قیمت خودرو has no January 1 measurement and stays out of New and Lost. Filter by movement, inspect the old or current result and export the selected group. From Domain Overview, click a movement count to open the corresponding rows.
4. Return to **Data providers**, open the import and choose January 2 to explore the related queries or questions. The two searches link back to each other. Revisiting the seed should never add a new unique query. The discovery graph replays saved evidence and cannot fetch new branches.

The adapter accepts one SerpApi Google web response or a JSON array, up to 5 MB, 500 searches, 31 UTC dates and 5,000 discovery rows per day. Use one exact query per day, stable IDs, explicit country, language and device, a dated successful search, page one and no location overrides. Combine dates in one file. Separate imports remain separate corpora. The operator confirms the effective scope independently. Requested parameters alone cannot prove location. The app checks consistency with the supplied scope.

The adapter reads organic positions, links and titles, related searches and questions. It discards unrelated response fields and stores the normalized bundle and dated discovery records. Keep authorized originals privately for reconciliation. Missing and explicitly empty blocks stay distinct. Gaps in organic positions create partial captures that remain inspectable but cannot drive comparisons. Depth means the reported organic slots, never an assumed top 100. Replaying the same batch, including in a different order, reuses the saved evidence. Changing a saved ranking under the same batch identity raises a conflict. Each report uses the active project's evidence only.

Position Changes uses the latest eligible observation of the exact keyword on each selected UTC day. The default comparison uses the preceding observed day in the same corpus, engine, market, language, device and depth. The comparison counts each query once at its best organic rank. Previous rank minus current rank gives places gained. Only a query measured twice can enter or leave the observed range. Queries outside both ranges count toward overlap but have no position to display. Paid and feature appearances do not establish an organic rank.

## Selection and evidence

| Priority and job | Candidate and treatment | Evidence needed before expansion |
|---|---|---|
| First, owned-site decisions | GSC for queries, pages, impressions and clicks. GA4 for organic landing sessions and conversions. Add Bing Webmaster as a separate source only when useful. | Match property, dates, time zone, filters, aggregation and channel. Preserve withheld queries and incomplete days. Reconcile against a consenting site's export. |
| First, technical evidence | Existing crawler, local Lighthouse and optional CrUX. | Hold page version and device fixed. Keep lab runs apart from field distributions. Show insufficient samples explicitly. |
| First Persian discovery pilot | Keywordchi, starting with operator exports. The [vendor guide](https://keywordchi.com/mcp-guide) could not be independently confirmed in this review. JetSEO may help read existing authorized projects. | Verify account eligibility, permitted exports, Persian spelling and intent coverage. Treat the brief's daily limits as unverified. Check live work separately. Do not infer free volume or difficulty. |
| Google positions and related searches | [SerpApi](https://serpapi.com/pricing) lists 250 free searches per month. The [search response](https://serpapi.com/search-api) and [related searches](https://serpapi.com/related-searches) support an offline pilot. Use saved local Google evidence as a control. | Confirm locale, timestamps, requested versus returned depth, rank order and missing blocks. Restrict any live pilot to a small matched sample. |
| Additional search capacity | [Bright Data MCP FAQ](https://docs.brightdata.com/products/mcp-server/faqs) describes 5,000 shared account credits per month and possible paid or negative balances beyond them. | Keep disabled pending account-level cost verification and a hard stop. Never count the same allowance twice or assume these terms apply to a standalone API. |
| Limited metric enrichment | Mangools, Ubersuggest, Kwinside and MrKeyword are research candidates. Use Trends exports as relative signals. | Check free API versus website entitlements, attribution, country support and repeatability. Keep distinct vendor metrics separate. Leave absent Iranian volume and difficulty blank. |
| Link coverage | First use owned exports, then a small Common Crawl sample or separately labelled Open PageRank signal. Defer Ahrefs DR pending product and attribution rights. | Measure unique referring domains, missing edges, freshness and compute cost. No score substitution or automatic penalty claims. |

## Conditions for enabling live providers

- Register each capability, permitted use, vendor terms, attribution, account, currency or credit unit, reset rule, geographic support, cache duration and source version. Keep keys on the server. Provide disconnect, failure and stale-data states.
- Before a request, check permitted use, hit the cache if eligible and atomically reserve a worst-case cost against a shared account ledger. Deduct reserved safety margin and outside usage. Block unknown price, balance, reset or scope. Stop on quota errors. Reconcile ambiguous timeouts before another attempt. Test concurrent workers, retries, revocation, day boundaries and account sharing.
- Cache by provider, engine, exact query, country, location, language, device, page, depth, time window and adapter version under the permitted project boundary. Display the observation time, origin and returned depth on exports and drill-downs. Fallback requires equivalent evidence and disclosure. Bing, Brave, global Persian and Iran Google are different measurements.
- Run a small authorized comparison on the intended host. Use خرید خودرو, طراحی سایت, سرور, a mixed Persian and Latin query and an English control. Compare Iran/fa against separate global/fa and English controls at matched times and devices. Check original spelling, ZWNJ, ي/ی and ك/ک, preserve raw terms, and record overlap at the common depth, rank disagreements, relevant new terms per request, latency, failures and credits. Reject unclear geography and review systematic disagreements before expansion.
- Confirm retention, derivative use, display and redistribution rights before activating each source. A free allowance alone does not establish those rights. Real-world comparisons remain open.

## Reassessment

The earlier W0/W1 review scored 46.34. Under the same 25-family calculation the current estimate is **46.71/100**. The first state below is its own family. The other two share a family with one further Organic Rankings state.

| Captured state | Previous | Current | Reason |
|---|---:|---:|---|
| 3 · Domain Overview | 32.50 | 37.50 | Controls rise from 1 to 2 with a selectable earlier date and movement drill-downs. |
| 5 · Organic Positions | 43.75 | 51.25 | Task rises from 2 to 3 with previous position, scoped entry and exit, evidence and filtered export. |
| 7 · Organic Rankings Overview | 32.50 | 37.50 | Controls rise from 1 to 2 with dated filters and linked movement groups. |

A second calculation averaged each dimension within each family, then across the 25 families. Layout scored 41.63, tasks 57.63, controls 47.46 and data 38.08. Applying weights of 25%, 30%, 20% and 25% to the unrounded means gives 46.70625. The 43 [matrix](SR_SCREEN_MATRIX.csv) rows match the embedded [scorecard](SR_ASSESSMENT.html) ratings and descriptions.

There is no extra credit for settings, guide pages or the number of sources listed. All layout and data ratings are unchanged. This is an analyst estimate against the captured SEO toolkit. It excludes other Semrush toolkits, live-provider accuracy and any claim of visual equivalence. The new browser journey checks behavior. It does not replace a paired reference comparison.
