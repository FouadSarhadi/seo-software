# Toolkit navigation and Search Discovery

[Offline interactive concept](discovery-preview.html) · [Delivery roadmap](roadmap.md) · [SEO atlas](index.html)

The preview is a design reference. Its eight Persian ideas, source labels and clicks are invented. It performs no live searches. The original report links lead to the atlas. Shortlisting is temporary.

## Navigation evidence and scope

On 12 December 2026 an inspection of primary HTML under the supplied Semrush archive excluded companion _files folders. All 42 SEO pages, four Traffic & Market pages, one AI page and the root Semrush page contain the same outer rail. The unrelated Backlinko page lacks it. Read .snav-sidebar-ribbon a in document order using aria-label, including the icon-only Home link. Captured paths below are reference paths only. Do not route local users to the vendor.

| Outer rail | Reference path | Studio scope |
| --- | --- | --- |
| Home | / | Recent projects, pinned views and job status using local data. |
| SEO | /seo/ | Full existing menu plus the proposed Extras tool. |
| AI | /ai-seo/overview/ | Reserve. Captured navigation includes Prompt Research and Prompt Tracking. |
| Traffic & Market | /analytics/traffic/ | Reserve. Four saved pages cover Traffic Analytics, Market Overview, Top Pages and Competitor Monitoring. |
| Local | /local-business/ | Reserve. |
| Content | /content/ | Reserve. Keep SEO Content Ideas in SEO. |
| Ad | /advertising/ | Reserve. |
| AI PR | /pr-toolkit/ | Reserve. |
| Social | /social-media/ | Reserve. |
| Reports | /my_reports/grid/ | Reuse saved reports and exports as available. |
| Apps | /apps/ | Reserve a future integration catalog. |

4B1 adds the outer toolkit rail beside the inner toolkit menu. Each toolkit has its own route namespace, active selection, remembered report, scroll position and compatible project context. Keep existing /seo links. Use a compact toolkit switcher and dismissible report drawer on narrow screens. Preserve visible labels, keyboard operation and Back. A reserved toolkit is clearly marked in the preview. In production group unavailable destinations behind an optional toolkit directory with status, avoiding empty report routes. The archived active/inactive list containers do not establish subscription rules or interaction outcomes.

The baseline remains 29 SEO destinations and 42 screen states. Count the outer rail and new Studio extensions separately. Distinguish Traffic & Market Top Pages from SEO Top Pages. Search Discovery goes in **SEO → Extras**, after Semrush Rank. The captured **Other** group remains separate.

## Search Discovery workflow

**4B2** adds an owned-query action to open a seed from GSC. **4B4** delivers the report using imports, permitted observations and first-party data. **7** connects Topic Research and briefs. **9** validates permitted live adapters and localization. No mandatory paid API. Keep local analysis usable without collectors.

1. Start with a seed or selected query. Choose provider, requested market, language and device. Show effective scope, capture date and source availability. Offer Persian modifiers such as چگونه، چرا، بهترین، قیمت، خرید، مقایسه and Persian alphabet expansions as generated probes. Only actual observations count as returned suggestions.
2. Default to a deduplicated table. Provide source tabs, question, comparison and commercial filters, include/exclude, groups, sort, shortlist, source evidence and export. The evidence panel shows all sightings, dates, original strings and order. For a question, include observed answer attribution, source link and expansion path where supplied. No invented answers. For Trends, keep topic IDs separate from literal query strings.
3. Offer a question tree and topic map as additional views. Show a real parent only when the capture supplies it. A set of suggestions returned for the same input is a sibling list. A display grouping by modifier does not establish a Google relationship. Cap recursion, flag cycles and expose truncation.
4. Match the project GSC query window separately, with a link to ranking pages and clicks, impressions, CTR and average position. An absent query is unobserved in that sample. A matching row with zero clicks remains zero. Show evidence overlap and first/last sightings. Do not translate occurrence counts, display order or Trends scores into monthly volume.
5. Send selected terms to Saved Keywords or Position Tracking with explicit campaign scope. Reuse the same evidence in Keyword Magic Questions and Related filters (screen 17), Keyword Overview (22), Topic Research cards and mind map (12), Strategy Builder (24–25) and briefs. Keep semantic similarity distinct from a search engine's observed related searches. Restore the original filters on return.

## Source priorities

| Priority and source | Evidence to preserve | Acquisition and limitations |
| --- | --- | --- |
| First · Google related searches | Actual query, related phrase, position within its block, date and locale | Parse supplied results or authorized captures. Separate bottom-of-page suggestions from refinements and other widgets. |
| First · People also ask | Question, parent or expansion path, step, answer source URL if available | Capture the observed depth and order. A collapsed question has no observed answer. [Google's explanation](https://developers.google.com/search/docs/appearance/featured-snippets) |
| First · Autocomplete | Exact prefix, returned string, order, language, geography and personalization status | Supplied exports or permitted provider access. Predictions can reflect language patterns, timing and location. [Google Autocomplete](https://support.google.com/websearch/answer/7368877?hl=en) |
| First · Google Trends | Top and rising associated queries and topics, property, window, geography and breakout flags | Start with the official CSV export. Distinguish relative interest and percentage change. [Google Trends](https://support.google.com/trends/answer/4355000) |
| First · GSC | Property-specific query performance and page evidence | Use the owned-search reader. Never infer competitors' query traffic. |
| Next · GA4 internal search | Aggregated view_search_results and search_term where configured | Separate user searches inside the site from acquisition keywords. Redact sensitive terms before retention. Zero results requires an additional signal. [Enhanced measurement](https://support.google.com/analytics/answer/9216061) |
| Next · Owned crawl and permitted feeds | FAQ headings, help articles, community post titles, question phrasing, URLs and date | Reuse crawl and community RSS/Atom readers. These are published topics, not proof of searches. |
| Optional · YouTube, Bing and shopping suggestions | Provider-specific vocabulary, video or product intent and scope | Use permitted exports or documented access. Test Persian coverage before enabling. Never substitute one platform for another. |

[AnswerThePublic's source guide](https://answerthepublic.zendesk.com/hc/en-us/articles/7299190956827-How-AnswerThePublic-Collects-Data) supports the multi-source approach. [Semrush Keyword Magic](https://www.semrush.com/knowledge-base/en/articles/18179593-how-to-use-the-keyword-magic-tool) documents question and related keyword exploration. [Google Search policy](https://developers.google.com/search/docs/essentials/spam-policies#machine-generated-traffic) disallows automated Search queries without express permission. An Iran VPS changes geography only. Prefer already collected authorized artifacts, official exports, and first-party connections. Record capability and permission before adding live adapters.

## Script changes and acceptance

- Add a versioned discovery artifact beside research/observation_bundle.py. Its current result contract requires a URL and rank, which many suggestions lack. Reference the same capture ID when available. Store provider, surface, root seed, exact input, capture ID, market requested/effective, device, language, time, retrieval status, parent observation, expansion step, slot, raw text, optional attribution, source row and checksum. Keep generated probes separate. Stable evidence IDs make replay idempotent.
- Adapt research/imports.py. The current question importer collapses (parent, child) across a whole file. Reproduced with rows (A, price, how much) and (B, price, how much). Only A survived. Include seed and capture scope in edge identity. A repeat within one capture can share a displayed edge while retaining row provenance. Keep identical edges from two dates, sources or seeds. Use versioned Persian normalization for grouping only, preserving spelling and ZWNJ.
- Reuse research/questions.py for bounded traversal and branch exports, with capture isolation. Preserve provider order before the existing alphabetical tree sort. Reuse the keyword transfer and report services. Avoid a second keyword database.
- Test raw and normalized Persian variants, duplicate replay, two seeds sharing an edge, multiple parents, cyclic questions, no-URL suggestions, failed and partial sources, geographic fallback, Trends topic vs query, GSC zero vs no match and identical selected IDs in UI and export. Never add a local extension to the archived parity denominator.
