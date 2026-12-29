# Phase 5 · Competitive analysis

Open Domain Overview in a project and import [the synthetic bundle](example-competition.json). Select Google, IR, fa, mobile, top 10 on 2026-01-02. Set the target to a.test, choose Domain + subdomains and enter b.test as competitor.

Five queries were measured. The target ranks for three, with four organic slots. The rival also ranks for three. They share red car and blue bike. The target alone ranks for red bike through shop.a.test. Only the rival ranks for blue car. Neither ranks for green. The paid slot never contributes. Exact host removes red bike.

Open Keyword Gap and select Weaker. For red car the rival ranks first and the target ranks second and third. Open the competing page to see the timestamp and evidence, then return to the same filtered table. The synthetic bundle includes no crawl. A saved project Site Audit with a matching requested URL supplies separate dated evidence. Compare Domains uses only the single shared query red car for the previous day. Other devices, depths and fallback markets are isolated.

## Interpretation

One corpus is one project observation bundle. Within it the latest complete observation for each exact query and UTC day wins, with capture ID breaking ties. The scope also pins engine, language, verified market, device and depth. Distinct keyword counts never imply search volume or site-wide traffic. Organic position rows retain duplicate hosts. Domain matching includes subdomains of the supplied hostname. Prefix and exact URL matching use strict canonical comparison keys. A prefix is literal, including the scheme.

[Semrush Keyword Gap](https://www.semrush.com/knowledge-base/en/articles/18178505-keyword-gap) informs the five-target workflow. Missing requires every competitor, Untapped requires any competitor. Shared requires all targets. Stronger and Weaker compare the best rank with every competitor. The scope is organic only.

[Semrush's topics announcement](https://www.semrush.com/news/478832-semrushs-new-topics-layer-helps-marketers-measure-brand-visibility-across-google-and-ai-search-in-one-view/) identifies the topic-level purpose of Organic Rankings 2.0. Sherlock groups by the first normalized word as an inspectable approximation. AI visibility and proprietary clustering remain unavailable. Every report uses imported observations. No remote collection runs on navigation.

Run tests/test_competitive.py for the sample reconciliation, cross-project isolation, multi-target classifications, dated replay and filtered export checks.
