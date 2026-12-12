const SEO_INVENTORY = {
  "families": [
    {
      "id": "family0",
      "label": "Project overview",
      "layout": "Project selector, date and effective market, KPI cards, sparklines, latest audit, campaign and source-status cards.",
      "action": "Open the filtered audit, positions or links behind a card; retain project and date.",
      "operation": "Project overview reader joins named, dated metric summaries from phases 3–8. Assemble widget coverage independently.",
      "sources": [
        "src/seo_analysis/app/audit.py",
        "src/seo_analysis/ui/audit_read.py"
      ],
      "screens": [
        40
      ],
      "scope": "project",
      "actions": [
        "audit-open",
        "detail",
        "change-scope"
      ],
      "manuals": []
    },
    {
      "id": "family1",
      "label": "Site Audit",
      "layout": "Project list, start/resume run, crawl summary, issue groups, affected pages, comparison, review and export. The inner workspace uses DS evidence; only the project list is witnessed in this capture.",
      "action": "Issue → affected URL → response evidence → review → compare two compatible runs.",
      "operation": "Adapt the DS audit read model, crawl runner and comparison operations; add project-level summaries and history. Rules and scope travel with scores.",
      "sources": [
        "src/seo_analysis/app/audit.py",
        "src/seo_analysis/ui/audit_read.py"
      ],
      "screens": [
        42
      ],
      "scope": "project",
      "actions": [
        "audit-open",
        "affected-url",
        "finding",
        "rerun",
        "export"
      ],
      "manuals": [
        [
          "Audit overview",
          "https://www.semrush.com/kb/540-site-audit-overview"
        ],
        [
          "Compare Crawls and Progress",
          "https://www.semrush.com/kb/545-site-audit-compare-crawls-progress"
        ]
      ]
    },
    {
      "id": "family2",
      "label": "Position Tracking",
      "layout": "Landscape, campaign target, tracked terms, best rank, prior rank, winners/losers, distribution and visibility. Devices/locations, tags and competitor tabs are visible navigation to specify.",
      "action": "Select term or date → saved SERP → inspect result/competitor; add a saved term to a campaign.",
      "operation": "Persist keyword memberships and capture expectations; derive series from completed, comparable observations. Normalize SERP features separately from organic slots.",
      "sources": [
        "src/seo_analysis/research/intelligence.py"
      ],
      "screens": [
        41
      ],
      "scope": "campaign",
      "actions": [
        "campaign",
        "serp",
        "filter"
      ],
      "manuals": []
    },
    {
      "id": "family3",
      "label": "Domain Overview",
      "layout": "Target/scope control, region/date, summary tiles, trend and country distribution, linked keyword and link panels.",
      "action": "Open Organic Positions or Referring Domains with the same target; each widget carries its own market and freshness.",
      "operation": "Compose organic and link summaries. Plug in link panels in phase 6 and measured AI in phase 8; preserve partial coverage.",
      "sources": [
        "src/seo_analysis/app/audit.py",
        "src/seo_analysis/ui/audit_read.py"
      ],
      "screens": [
        3
      ],
      "scope": "target",
      "actions": [
        "change-scope",
        "detail",
        "gap"
      ],
      "manuals": []
    },
    {
      "id": "family4",
      "label": "Organic Rankings",
      "layout": "Overview, Positions and Competitors tabs; rank buckets, delta/trend, sortable query rows, overlap and competitor table.",
      "action": "Open a keyword’s SERP, the ranking page, or a competitor domain from a selected row.",
      "operation": "Build domain/query/page projections over one declared corpus and matched observation windows; compare membership and rank changes separately.",
      "sources": [
        "src/seo_analysis/research/intelligence.py"
      ],
      "screens": [
        7,
        5,
        6
      ],
      "scope": "target",
      "actions": [
        "filter",
        "serp",
        "competing-page"
      ],
      "manuals": []
    },
    {
      "id": "family5",
      "label": "Top Pages",
      "layout": "URL table, ranked-term and estimated-traffic columns, new/lost filters and historical deltas.",
      "action": "Select a URL → filter positions to that URL and scope; inspect the terms behind its total.",
      "operation": "Aggregate rankings by URL before optional estimates; version the model and denominator. Join GSC only for an authorized property as a distinct measure.",
      "sources": [
        "src/seo_analysis/connectors/search_console.py",
        "src/seo_analysis/reporting/workbook.py"
      ],
      "screens": [
        8
      ],
      "scope": "target",
      "actions": [
        "competing-page",
        "detail",
        "filter"
      ],
      "manuals": []
    },
    {
      "id": "family6",
      "label": "Compare Domains",
      "layout": "Multi-target selector, comparison metrics, sortable rows and distribution charts. The archived example is an IMDb demo.",
      "action": "Select one target → Domain Overview with scope intact.",
      "operation": "Compare targets against the same source, date and metric definition; surface the covered subset independently for each optional measure.",
      "sources": [
        "src/seo_analysis/connectors/search_console.py",
        "src/seo_analysis/reporting/workbook.py"
      ],
      "screens": [
        2
      ],
      "scope": "comparison",
      "actions": [
        "change-scope",
        "detail"
      ],
      "manuals": []
    },
    {
      "id": "family7",
      "label": "Keyword Gap",
      "layout": "Target comparison, keyword type, shared/missing/unique groups, filters and keyword table.",
      "action": "Select competitor-only terms → save a list → start tracking.",
      "operation": "Extend competitor_gaps across explicit target scopes and a shared query universe. Preserve the reason a rank is missing.",
      "sources": [
        "src/seo_analysis/research/intelligence.py"
      ],
      "screens": [
        4
      ],
      "scope": "comparison",
      "actions": [
        "gap",
        "competing-page",
        "saved-list"
      ],
      "manuals": []
    },
    {
      "id": "family8",
      "label": "Backlink Gap",
      "layout": "Target picker, prospective referring-domain table, matched targets and link counts.",
      "action": "Select a prospect → inspect source edges → add to review.",
      "operation": "Intersect referring sets from the phase 6 link store, with a coverage entry for each target.",
      "sources": [
        "src/seo_analysis/research/imports.py",
        "src/seo_analysis/research/intelligence.py"
      ],
      "screens": [
        1
      ],
      "scope": "comparison",
      "actions": [
        "gap",
        "link-review",
        "detail"
      ],
      "manuals": []
    },
    {
      "id": "family9",
      "label": "Keyword Overview",
      "layout": "Single and bulk inputs, national/global volume, difficulty, intent, trends and SERP table; show supported fields per source.",
      "action": "Keyword → organic result → URL evidence; selected bulk rows → saved list or tracking campaign.",
      "operation": "Query summary and bulk lookup share metric and SERP readers. Keep vendor estimates, raw terms and observed ranks distinct.",
      "sources": [
        "src/seo_analysis/research/imports.py",
        "src/seo_analysis/research/intelligence.py"
      ],
      "screens": [
        22,
        23
      ],
      "scope": "keyword",
      "actions": [
        "serp",
        "saved-list",
        "change-scope"
      ],
      "manuals": []
    },
    {
      "id": "family10",
      "label": "Keyword Magic Tool",
      "layout": "Keyword group tree, match mode, include/exclude terms, intent/volume/difficulty filters and results grid.",
      "action": "Filter a seed → select rows → save keywords; open a term in Overview.",
      "operation": "Add deterministic matching over a versioned Persian term corpus; expose corpus size, coverage and alias rules for each match mode.",
      "sources": [
        "src/seo_analysis/research/imports.py",
        "src/seo_analysis/research/intelligence.py"
      ],
      "screens": [
        17,
        18,
        19
      ],
      "scope": "keyword",
      "actions": [
        "filter",
        "select",
        "saved-list"
      ],
      "manuals": []
    },
    {
      "id": "family11",
      "label": "Keyword Magic Tool 2.0",
      "layout": "Topic and subtopic panels, keyword/prompt views and bulk table. Reuse the keyword grid across both Magic tools.",
      "action": "Topic → related terms → save selection; prompt rows open their evidence when available.",
      "operation": "Add a topic-membership projection to the keyword catalog. Keep prompt and keyword populations separate; measured AI enrichment enters in phase 8.",
      "sources": [
        "src/seo_analysis/research/content_plan.py",
        "src/seo_analysis/research/imports.py",
        "src/seo_analysis/research/intelligence.py",
        "src/seo_analysis/research/questions.py"
      ],
      "screens": [
        20,
        21
      ],
      "scope": "keyword",
      "actions": [
        "filter",
        "detail",
        "saved-list"
      ],
      "manuals": [
        [
          "Keyword Magic 2.0",
          "https://www.semrush.com/knowledge-base/en/articles/18624234-keyword-magic-tool-2-0"
        ]
      ]
    },
    {
      "id": "family12",
      "label": "Keyword Strategy Builder",
      "layout": "Keyword table and topics/pages views of one plan; cluster, pillar and subpage assignments; tags and filters.",
      "action": "Switch table/tree without losing assignments; send a topic to a brief.",
      "operation": "Persist DS query clusters, page targets and editorial edits; separate automatic suggestions from accepted assignments.",
      "sources": [
        "src/seo_analysis/research/content_plan.py",
        "src/seo_analysis/research/imports.py",
        "src/seo_analysis/research/intelligence.py",
        "src/seo_analysis/research/questions.py"
      ],
      "screens": [
        24,
        25
      ],
      "scope": "project",
      "actions": [
        "editor",
        "select",
        "detail"
      ],
      "manuals": []
    },
    {
      "id": "family13",
      "label": "Saved Keywords",
      "layout": "List creation, list membership, tags and bulk actions. The capture shows the entry screen; these interactions are proposed DS behavior.",
      "action": "Save from discovery → reopen list → deduplicate selections → send to campaign or brief.",
      "operation": "Add project-scoped list and membership persistence linked to raw keyword identity and market.",
      "sources": [
        "src/seo_analysis/research/imports.py",
        "src/seo_analysis/research/intelligence.py"
      ],
      "screens": [
        26
      ],
      "scope": "project",
      "actions": [
        "saved-list",
        "campaign",
        "export"
      ],
      "manuals": [
        [
          "Lists, country, tags, duplicate/move and export",
          "https://www.semrush.com/kb/1651-how-to-use-saved-keywords"
        ]
      ]
    },
    {
      "id": "family14",
      "label": "Topic Research",
      "layout": "Seed form and result cards, questions, headings and saved ideas.",
      "action": "Select a topic card → inspect citations → create a brief.",
      "operation": "Reuse topic/question and content-plan operations; add saved ideas with per-row references.",
      "sources": [
        "src/seo_analysis/research/content_plan.py",
        "src/seo_analysis/research/questions.py"
      ],
      "screens": [
        13,
        12
      ],
      "scope": "keyword",
      "actions": [
        "editor",
        "detail",
        "refresh"
      ],
      "manuals": []
    },
    {
      "id": "family15",
      "label": "SEO Content Template",
      "layout": "Target/location form, competitor pages, suggested terms, brief sections and export.",
      "action": "Open a suggested term or source page; send a brief to the editor.",
      "operation": "Generate briefs from a selected, dated SERP and selected crawl records. Attach page/row evidence per recommendation.",
      "sources": [
        "src/seo_analysis/analysis/review.py",
        "src/seo_analysis/research/content_plan.py"
      ],
      "screens": [
        9
      ],
      "scope": "keyword",
      "actions": [
        "editor",
        "detail",
        "export"
      ],
      "manuals": []
    },
    {
      "id": "family16",
      "label": "SEO Writing Assistant",
      "layout": "Entry and editor, keyword/market input, brief attachment and per-passage suggestions. The saved editor has no scored document.",
      "action": "Inspect a suggestion → see supporting evidence → accept or dismiss; save the revision.",
      "operation": "Add a draft/revision store and Persian text checks; reserve external checks such as plagiarism for a verified provider.",
      "sources": [
        "src/seo_analysis/analysis/review.py",
        "src/seo_analysis/research/content_plan.py"
      ],
      "screens": [
        11,
        10
      ],
      "scope": "project",
      "actions": [
        "editor",
        "refresh"
      ],
      "manuals": [
        [
          "Passage highlights and editor categories",
          "https://www.semrush.com/knowledge-base/en/articles/18179872-seo-writing-assistant"
        ]
      ]
    },
    {
      "id": "family17",
      "label": "Sources Overview",
      "layout": "Brand and competitor inputs, future cited-source table and answer evidence. The archive shows setup.",
      "action": "Open a source → supporting prompt, model, dated answer and citation.",
      "operation": "Add prompt-run and citation records; do not infer a mention from a backlink or a citation from a mention.",
      "sources": [],
      "screens": [
        39
      ],
      "scope": "comparison",
      "actions": [
        "detail",
        "filter",
        "export"
      ],
      "manuals": [
        [
          "Cited domains, URLs, prompts and answers",
          "https://www.semrush.com/knowledge-base/en/articles/18782943-sources-overview"
        ]
      ]
    },
    {
      "id": "family18",
      "label": "Backlink Analytics",
      "layout": "Entry, Overview, Backlinks (All/Best), Anchors, Outbound Domains, Bulk Analysis and Network Graph. Graph drill-down is gated in the archive.",
      "action": "Click a group, edge or domain → supporting source/target URLs; pass a subset to audit.",
      "operation": "Dated edge store. Best applies active, follow, text, content placement, mobile-friendly and one per referring domain. The representative tie-break is open. Indexed Pages drills into URL-scoped edge counts.",
      "sources": [
        "src/seo_analysis/analysis/checks.py",
        "src/seo_analysis/research/imports.py",
        "src/seo_analysis/research/intelligence.py",
        "src/seo_analysis/web/extract.py"
      ],
      "screens": [
        31,
        37,
        32,
        33,
        30,
        36,
        34,
        35
      ],
      "scope": "target",
      "actions": [
        "filter",
        "detail",
        "link-review"
      ],
      "manuals": [
        [
          "Three-tier network and node detail",
          "https://www.semrush.com/kb/1283-backlink-network-graph-report"
        ],
        [
          "Indexed Pages",
          "https://www.semrush.com/kb/505-backlinks-indexed-pages-report"
        ]
      ]
    },
    {
      "id": "family19",
      "label": "Referring Domains",
      "layout": "Domain rows, new/lost timeline, attributes and filters.",
      "action": "Open a referring domain → filter the underlying link rows.",
      "operation": "Aggregate edges by declared host or registrable-domain rules; represent first seen, last observed and confirmed disappearance.",
      "sources": [
        "src/seo_analysis/research/imports.py",
        "src/seo_analysis/research/intelligence.py"
      ],
      "screens": [
        38
      ],
      "scope": "target",
      "actions": [
        "detail",
        "link-review",
        "filter"
      ],
      "manuals": []
    },
    {
      "id": "family20",
      "label": "Backlink Audit",
      "layout": "Setup/About, Overview and Audit; issue review and status. Additional action tabs need their own behavior specifications.",
      "action": "Open risk evidence → mark reviewed → inspect decision history or export selection.",
      "operation": "Reuse the review-history pattern with link identities; version risk rules. Manual disposition and any later external submission are separate actions.",
      "sources": [
        "src/seo_analysis/research/imports.py",
        "src/seo_analysis/research/intelligence.py"
      ],
      "screens": [
        29,
        28,
        27
      ],
      "scope": "campaign",
      "actions": [
        "link-review",
        "refresh",
        "export"
      ],
      "manuals": []
    },
    {
      "id": "family21",
      "label": "On Page SEO Checker",
      "layout": "Page/keyword setup; proposed per-page ideas backed by crawl and comparison evidence. Capture is a landing screen.",
      "action": "Select an idea → source page or crawl finding → review.",
      "operation": "Use sampled_page_comparisons, crawl findings and refresh candidates; join only compatible dates and coverage.",
      "sources": [
        "src/seo_analysis/analysis/review.py",
        "src/seo_analysis/research/content_plan.py"
      ],
      "screens": [
        14
      ],
      "scope": "campaign",
      "actions": [
        "editor",
        "affected-url",
        "detail"
      ],
      "manuals": [
        [
          "Overview, Optimization Ideas, Top 10 Benchmarking, Idea Tasks",
          "https://www.semrush.com/kb/564-on-page-seo-checker-overview"
        ]
      ]
    },
    {
      "id": "family22",
      "label": "Sensor",
      "layout": "Volatility series, categories, deviations, winners/losers, drill-down to tracked terms.",
      "action": "Open a spike → terms with changed SERPs and sample coverage.",
      "operation": "Add a fixed-cohort, versioned turnover calculation. Exclude failed captures and separate panel changes from SERP movement.",
      "sources": [
        "src/seo_analysis/research/intelligence.py"
      ],
      "screens": [
        16
      ],
      "scope": "market",
      "actions": [
        "change-scope",
        "detail",
        "filter"
      ],
      "manuals": [
        [
          "Fixed keyword panel and edit distance",
          "https://www.semrush.com/kb/653-how-is-the-sensor-score-calculated"
        ]
      ]
    },
    {
      "id": "family23",
      "label": "Domain Rank (Semrush Rank reference)",
      "layout": "Market/date selector, sortable domains, ranking and winners/losers.",
      "action": "Open a domain → its scored observations and coverage.",
      "operation": "Compute a ranking within a named corpus, publish its inclusion rule and ties; broad market ranking requires sufficiently representative coverage.",
      "sources": [],
      "screens": [
        15
      ],
      "scope": "market",
      "actions": [
        "change-scope",
        "filter",
        "detail"
      ],
      "manuals": []
    },
    {
      "id": "family24",
      "label": "Organic Rankings 2.0",
      "scope": "target",
      "layout": "Domain and market → topic/subtopic → observed search terms and AI prompts",
      "action": "Same topic can contain both kinds; absence of AI captures leaves the search side usable.",
      "operation": "Read the dated topic memberships by target. Show separate search and AI coverage.",
      "sources": [],
      "screens": [],
      "manuals": [
        [
          "Organic Rankings 2.0",
          "https://www.semrush.com/kb/1660-organic-rankings-20"
        ]
      ],
      "actions": [
        "detail",
        "filter"
      ]
    },
    {
      "id": "family25",
      "label": "SEOquake",
      "scope": "external",
      "layout": "Extension destination → page toolbar or SERP overlay → page metrics",
      "action": "The sidebar opens the intended destination; installing an extension requires its own delivery decision.",
      "operation": "External launch/help destination; a browser overlay requires a separate extension.",
      "sources": [],
      "screens": [],
      "manuals": [
        [
          "SEOquake",
          "https://www.seoquake.com/guide/configuration/fast.html"
        ]
      ],
      "actions": [
        "access"
      ]
    },
    {
      "id": "family26",
      "label": "Organic Traffic Insights",
      "scope": "project",
      "layout": "Property and date → landing pages → Search Console queries and analytics totals",
      "action": "A page with two queries retains its page-level sessions once; no fabricated query conversions.",
      "operation": "Join authorized GSC/GA4 at a compatible page and period grain.",
      "sources": [],
      "screens": [],
      "manuals": [
        [
          "Organic Traffic Insights",
          "https://www.semrush.com/knowledge-base/en/articles/18180231-connecting-organic-traffic-insights-with-your-google-accounts"
        ]
      ],
      "actions": [
        "detail",
        "change-scope"
      ]
    },
    {
      "id": "family27",
      "label": "Link Building",
      "scope": "campaign",
      "layout": "Campaign → prospective referring sites → in-progress review → monitored links",
      "action": "A contacted prospect only advances to acquired on supporting link evidence.",
      "operation": "Save prospects and verify the observed source/target link at a dated recheck.",
      "sources": [],
      "screens": [],
      "manuals": [
        [
          "Link Building",
          "https://www.semrush.com/knowledge-base/en/articles/18180144-how-to-track-your-progress-and-set-up-alert-emails-for-your-campaigns"
        ]
      ],
      "actions": [
        "link-review",
        "refresh"
      ]
    },
    {
      "id": "projects",
      "label": "Projects",
      "scope": "project",
      "layout": "Project list → selected project → Dashboard or project tools.",
      "action": "Select a project and preserve its identity on navigation.",
      "operation": "History project lookup; existing workbench project management.",
      "sources": [
        "src/seo_analysis/storage/history.py"
      ],
      "screens": [43],
      "manuals": [],
      "actions": [
        "open-workspace",
        "audit-open"
      ]
    }
  ],
  "screens": [
    {
      "id": 1,
      "title": "Backlink Gap",
      "capture": "seo/competitive analysis/backlink gap/samatoos.ir_ Backlink Gap _ Semrush.html",
      "sha256": "4408792fab221eb9dc72ffab30bc69b36d23b5e74644e9b2cf2f18d5e1ad0f16",
      "grade": "Observed table",
      "witness": "3,951",
      "job": "Select five targets and show how many each referring domain links to.",
      "data": "Compare imported backlinks per target. Add a multi-target link index, repeatable domain scoping, first/last observation and market-independent link filters.",
      "test": "A source host linking to two pages on one rival counts as one matched rival. A partial import leaves unmatched targets unknown.",
      "columns": [
        "Referring Domain 1 – 100 ( 3,951 )",
        "AS",
        "Monthly Visits",
        "Matches",
        "samatoos.ir samatoos.ir",
        "faragostar.net faragostar.net",
        "ican.ir ican.ir",
        "automation.yar.cloud automation.yar.cloud",
        "chargoon.com chargoon.com"
      ],
      "controls": [
        [
          "Send feedback",
          "access"
        ],
        [
          "Select scope",
          "change-scope"
        ],
        [
          "Add domain",
          "change-scope"
        ],
        [
          "Find prospects",
          "refresh"
        ],
        [
          "Clear all",
          "filter"
        ],
        [
          "Select domain",
          "change-scope"
        ],
        [
          "Best",
          "filter"
        ],
        [
          "Weak",
          "filter"
        ],
        [
          "Strong",
          "filter"
        ],
        [
          "Shared",
          "filter"
        ],
        [
          "Unique",
          "filter"
        ],
        [
          "All",
          "filter"
        ],
        [
          "Authority Score",
          "inspect-control"
        ],
        [
          "Advanced filters",
          "filter"
        ],
        [
          "Export",
          "export"
        ],
        [
          "Row action (repeated)",
          "inspect-control"
        ],
        [
          "Reload page",
          "refresh"
        ]
      ],
      "navVariant": 1,
      "zones": [
        "Compared domains and target scope",
        "Authority and referring-domain comparison charts",
        "Prospects by shared linking domain and matched rivals"
      ]
    },
    {
      "id": 2,
      "title": "Compare Domains",
      "capture": "seo/competitive analysis/compare domains/imdb.com_ Compare Domains.html",
      "sha256": "7b7317acefa9e225c9669041db77ac56423167129123bfb558c14d96e4de5136",
      "grade": "Vendor demo",
      "witness": "live demo",
      "job": "Compare reach and link strength across a chosen peer group.",
      "data": "Requires a comparable domain corpus, traffic estimates and link graph. The saved US demo uses imdb.com.",
      "test": "Changing target scope must recompute both numerator and peer denominator. Keep demo data out of a customer project.",
      "columns": [
        "Domain",
        "Authority score",
        "Semrush Rank",
        "Org. Traffic",
        "Org. Keywords",
        "Backlinks",
        "Ref. Domains",
        "Paid Keywords",
        "Paid Traffic Cost",
        "Keyword",
        "Volume"
      ],
      "controls": [
        [
          "Send feedback",
          "access"
        ],
        [
          "Worldwide",
          "change-scope"
        ],
        [
          "US",
          "change-scope"
        ],
        [
          "UK",
          "change-scope"
        ],
        [
          "DE",
          "change-scope"
        ],
        [
          "Select option",
          "inspect-control"
        ],
        [
          "Get free trial",
          "access"
        ],
        [
          "Exit demo",
          "open-workspace"
        ],
        [
          "Organic",
          "filter"
        ],
        [
          "Paid",
          "filter"
        ],
        [
          "Backlinks",
          "open-workspace"
        ],
        [
          "Days",
          "change-scope"
        ],
        [
          "Months",
          "change-scope"
        ],
        [
          "From date",
          "change-scope"
        ],
        [
          "To Date field",
          "change-scope"
        ],
        [
          "Export traffic data to",
          "export"
        ],
        [
          "Missing",
          "filter"
        ],
        [
          "Weak",
          "filter"
        ],
        [
          "Row action (repeated)",
          "inspect-control"
        ],
        [
          "View details",
          "detail"
        ],
        [
          "Suggest widget",
          "inspect-control"
        ]
      ],
      "navVariant": 1,
      "zones": [
        "Five target selectors and shared database",
        "Traffic-share and channel comparison",
        "Target-by-metric table; captured IMDb demo"
      ]
    },
    {
      "id": 3,
      "title": "Domain Overview",
      "capture": "seo/competitive analysis/domain overview/samatoos.ir_ Domain Overview.html",
      "sha256": "cb92696bacc9ff49f71fc6cf1bf1ee6b1e256f36f798751a57440993d44473aa",
      "grade": "Observed summary",
      "witness": "Organic traffic 96",
      "job": "Inspect search, authority, links and AI coverage for one target.",
      "data": "Compose separate provider aggregates and dated observations. First-party analytics covers the connected property only.",
      "test": "Preserve the scope and timestamp of each card. A failed citation provider cannot zero out an organic-traffic card.",
      "columns": [
        "Countries",
        "Visibility",
        "Mentions",
        "Referring Page Title / Referring Page URL",
        "Anchor Text / Link URL",
        "Type",
        "Anchor",
        "Domains",
        "Backlinks",
        "Root Domain",
        "Country/IP",
        "Title & URL"
      ],
      "controls": [
        [
          "Send feedback",
          "access"
        ],
        [
          "Export Overview report to PDF",
          "export"
        ],
        [
          "Worldwide",
          "change-scope"
        ],
        [
          "US",
          "change-scope"
        ],
        [
          "UK",
          "change-scope"
        ],
        [
          "DE",
          "change-scope"
        ],
        [
          "Select option",
          "inspect-control"
        ],
        [
          "Select device",
          "change-scope"
        ],
        [
          "Select time period",
          "change-scope"
        ],
        [
          "Get free trial",
          "access"
        ],
        [
          "Hide banner",
          "local-ui"
        ],
        [
          "AI Search",
          "open-workspace"
        ],
        [
          "Google Search",
          "open-workspace"
        ],
        [
          "1M",
          "change-scope"
        ],
        [
          "6M",
          "change-scope"
        ],
        [
          "1Y",
          "change-scope"
        ],
        [
          "2Y",
          "change-scope"
        ],
        [
          "All time",
          "change-scope"
        ],
        [
          "Days",
          "change-scope"
        ],
        [
          "Months",
          "change-scope"
        ],
        [
          "Export Traffic report",
          "export"
        ],
        [
          "Manage notes",
          "detail"
        ],
        [
          "Organic",
          "filter"
        ],
        [
          "Paid",
          "filter"
        ],
        [
          "Top 3 keywords",
          "filter"
        ],
        [
          "Top 4 to 10 keywords",
          "filter"
        ],
        [
          "Top 11 to 20 keywords",
          "filter"
        ],
        [
          "Top 21 to 50 keywords",
          "filter"
        ],
        [
          "Top 51 to 100 keywords",
          "filter"
        ],
        [
          "SERP features",
          "filter"
        ],
        [
          "Export Backlinks report",
          "export"
        ],
        [
          "View details",
          "detail"
        ],
        [
          "View full report",
          "detail"
        ],
        [
          "Export top anchors report",
          "export"
        ],
        [
          "descending",
          "filter"
        ],
        [
          "Export reffering domains report",
          "export"
        ],
        [
          "Export indexed pages report",
          "export"
        ]
      ],
      "navVariant": 2,
      "zones": [
        "Target, country, device and report date",
        "Organic traffic, keyword and referring-domain cards",
        "Country distribution and trend; organic and link drill-downs"
      ]
    },
    {
      "id": 4,
      "title": "Keyword Gap",
      "capture": "seo/competitive analysis/keyword gap/samatoos.ir_ Keyword Gap.html",
      "sha256": "50a6facd0a7cd2068978fd35dc276408c80375fbbb5f45d59aa921502a2b0111",
      "grade": "Observed table with scope gate",
      "witness": "All 377",
      "job": "Compare shared, missing and weak rankings for selected domains.",
      "data": "DS already computes capture-scoped sets. Broader discovery needs country-specific SERPs, a peer universe and aligned rank depth.",
      "test": "A shared query at ranks 11 and 1 is shared and may also be weak. Block comparison across devices or collection dates.",
      "columns": [
        "Keyword",
        "Volume",
        "Intent",
        "samatoos.ir",
        "faragostar.net",
        "ican.ir",
        "automation.yar.cloud",
        "chargoon.com",
        "KD%",
        "CPC",
        "Com.",
        "Results"
      ],
      "controls": [
        [
          "Send feedback",
          "access"
        ],
        [
          "Export Keyword Gap report to PDF",
          "export"
        ],
        [
          "United States",
          "change-scope"
        ],
        [
          "Select device",
          "change-scope"
        ],
        [
          "Select time period",
          "change-scope"
        ],
        [
          "Select results scope",
          "filter"
        ],
        [
          "Select option",
          "inspect-control"
        ],
        [
          "Enter URL",
          "change-scope"
        ],
        [
          "Compare",
          "change-scope"
        ],
        [
          "Cancel",
          "local-ui"
        ],
        [
          "Organic keywords",
          "filter"
        ],
        [
          "Paid keywords",
          "filter"
        ],
        [
          "PLA keywords",
          "filter"
        ],
        [
          "Select keyword type for each domain",
          "filter"
        ],
        [
          "Upgrade to Guru",
          "access"
        ],
        [
          "Close notification",
          "local-ui"
        ],
        [
          "Filter by keyword",
          "filter"
        ],
        [
          "Filter",
          "filter"
        ],
        [
          "Select position",
          "filter"
        ],
        [
          "Select volume range",
          "filter"
        ],
        [
          "Select Keyword Difficulty",
          "filter"
        ],
        [
          "Select keyword intent",
          "filter"
        ],
        [
          "Select advanced filters",
          "filter"
        ],
        [
          "Row action (repeated)",
          "inspect-control"
        ],
        [
          "Scroll down to details",
          "local-ui"
        ],
        [
          "samatoos.ir",
          "inspect-control"
        ],
        [
          "faragostar.net",
          "inspect-control"
        ],
        [
          "ican.ir",
          "inspect-control"
        ],
        [
          "automation.yar.cloud",
          "inspect-control"
        ],
        [
          "chargoon.com",
          "inspect-control"
        ],
        [
          "Show keyword details for samatoos.ir",
          "detail"
        ],
        [
          "Shared 1",
          "filter"
        ],
        [
          "Missing 1",
          "filter"
        ],
        [
          "Weak 1",
          "filter"
        ],
        [
          "Strong 0",
          "filter"
        ],
        [
          "Untapped 364",
          "filter"
        ],
        [
          "Unique 3",
          "filter"
        ],
        [
          "All 377",
          "filter"
        ],
        [
          "Save keywords",
          "saved-list"
        ],
        [
          "Export",
          "export"
        ],
        [
          "Export keyword details",
          "export"
        ],
        [
          "Select all keywords",
          "select"
        ],
        [
          "descending",
          "filter"
        ]
      ],
      "navVariant": 1,
      "zones": [
        "Owned target and rival scopes",
        "Overlap groups and keyword-type controls",
        "Keyword rows with one position per target"
      ]
    },
    {
      "id": 5,
      "title": "Organic Positions",
      "capture": "seo/competitive analysis/organic rankings all positions/samatoos.ir_ Positions, Organic Rankings.html",
      "sha256": "915089d791dcaa731d7860bafdda6d3d306192460d0f94cf8cb414bcfb7e0f33",
      "grade": "Observed table",
      "witness": "Keywords 32",
      "job": "Find queries, URLs and movement for a target across the regional keyword corpus.",
      "data": "Need ongoing keyword discovery, result type, observed rank and volume from a stable market-specific index.",
      "test": "For one query, preserve organic position separately from SERP feature appearances and an unobserved result.",
      "columns": [
        "Keyword",
        "Intent",
        "Prev. position",
        "Position",
        "SF",
        "Traffic",
        "Traffic %",
        "Volume",
        "KD %",
        "URL",
        "Com.",
        "Results",
        "Updated"
      ],
      "controls": [
        [
          "Send feedback",
          "access"
        ],
        [
          "Export Positions report to PDF",
          "export"
        ],
        [
          "AF 33",
          "change-scope"
        ],
        [
          "US 32",
          "change-scope"
        ],
        [
          "DE 16",
          "change-scope"
        ],
        [
          "Select option",
          "inspect-control"
        ],
        [
          "Select device",
          "change-scope"
        ],
        [
          "Select time period",
          "change-scope"
        ],
        [
          "All Positions",
          "filter"
        ],
        [
          "Organic",
          "filter"
        ],
        [
          "SERP Features",
          "filter"
        ],
        [
          "Filter by keyword",
          "filter"
        ],
        [
          "Filter",
          "filter"
        ],
        [
          "Select position range",
          "filter"
        ],
        [
          "Select volume range",
          "filter"
        ],
        [
          "Select keyword difficulty",
          "filter"
        ],
        [
          "Select keyword intent",
          "filter"
        ],
        [
          "Select SERP feature",
          "filter"
        ],
        [
          "Select advanced filters",
          "filter"
        ],
        [
          "32 keywords, open Organic Keywords Trend",
          "detail"
        ],
        [
          "Traffic is 31, open Estimated Traffic Trend",
          "detail"
        ],
        [
          "Manage notes",
          "detail"
        ],
        [
          "1M",
          "change-scope"
        ],
        [
          "6M",
          "change-scope"
        ],
        [
          "1Y",
          "change-scope"
        ],
        [
          "2Y",
          "change-scope"
        ],
        [
          "All time",
          "change-scope"
        ],
        [
          "Save keywords",
          "saved-list"
        ],
        [
          "Manage columns 13/15",
          "columns"
        ],
        [
          "Manage table columns. Columns shown: 13 out of 15",
          "columns"
        ],
        [
          "Export position changes data",
          "export"
        ],
        [
          "Select all keywords",
          "select"
        ],
        [
          "descending",
          "filter"
        ],
        [
          "Row action (repeated)",
          "inspect-control"
        ]
      ],
      "navVariant": 2,
      "zones": [
        "Domain, database and position filter",
        "Rank bucket and SERP-feature trend",
        "Keyword, old/current position and ranking URL"
      ]
    },
    {
      "id": 6,
      "title": "Organic Competitors",
      "capture": "seo/competitive analysis/organic rankings competitors/samatoos.ir_ Competitors, Organic Rankings.html",
      "sha256": "c0821d920ac8e6427ed7d65f6aed00dd7a9c2d15290987f7f73bc4bfbb6011a1",
      "grade": "Observed table",
      "witness": "Organic Competitors 155",
      "job": "Discover search rivals using overlapping organic queries.",
      "data": "Add a discovery index, versioned competitor score and minimum coverage. Imported samples supply known rivals.",
      "test": "With one shared query and two candidate rivals of very different size, report intersection counts and disclose the scoring denominator.",
      "columns": [
        "Domain",
        "Com. Level",
        "Common Keywords",
        "SE Keywords",
        "Traffic",
        "Costs",
        "Paid Keywords"
      ],
      "controls": [
        [
          "Send feedback",
          "access"
        ],
        [
          "Export Competitors report to PDF",
          "export"
        ],
        [
          "AF 33",
          "change-scope"
        ],
        [
          "US 32",
          "change-scope"
        ],
        [
          "DE 16",
          "change-scope"
        ],
        [
          "Select option",
          "inspect-control"
        ],
        [
          "Select device",
          "change-scope"
        ],
        [
          "Select time period",
          "change-scope"
        ],
        [
          "Export organic competitors data",
          "export"
        ],
        [
          "descending",
          "filter"
        ],
        [
          "Row action (repeated)",
          "inspect-control"
        ]
      ],
      "navVariant": 2,
      "zones": [
        "Target and market",
        "Competitive positioning plot",
        "Rival domains and common keywords"
      ]
    },
    {
      "id": 7,
      "title": "Organic Rankings Overview",
      "capture": "seo/competitive analysis/organic rankings overview/samatoos.ir_ Overview, Organic Rankings.html",
      "sha256": "c849e9c4c447b7b4e65e9119dcd3e089817dd25888e5d683625c5c1dd137c676",
      "grade": "Observed summary",
      "witness": "Non-Branded Traffic 31",
      "job": "Review keyword distribution and branded versus generic estimated search traffic.",
      "data": "Need dated country-specific result snapshots, branded-query classification and modelled CTR by position.",
      "test": "Keep sums of rank buckets tied to the eligible distinct query population. Record brand classification uncertainty.",
      "columns": [
        "Keyword",
        "Position",
        "SF",
        "Volume",
        "Traffic %",
        "Intent",
        "Keywords",
        "Traffic",
        "URL",
        "Subdomain",
        "Domain",
        "Common Keywords",
        "Com. Level"
      ],
      "controls": [
        [
          "Send feedback",
          "access"
        ],
        [
          "Export Overview report to PDF",
          "export"
        ],
        [
          "AF 33",
          "change-scope"
        ],
        [
          "US 32",
          "change-scope"
        ],
        [
          "DE 16",
          "change-scope"
        ],
        [
          "Select option",
          "inspect-control"
        ],
        [
          "Select device",
          "change-scope"
        ],
        [
          "Select time period",
          "change-scope"
        ],
        [
          "32 keywords, open Organic Keywords Trend",
          "detail"
        ],
        [
          "Traffic is 31, open Estimated Traffic Trend",
          "detail"
        ],
        [
          "Manage notes",
          "detail"
        ],
        [
          "1M",
          "change-scope"
        ],
        [
          "6M",
          "change-scope"
        ],
        [
          "1Y",
          "change-scope"
        ],
        [
          "2Y",
          "change-scope"
        ],
        [
          "All time",
          "change-scope"
        ],
        [
          "All Positions",
          "filter"
        ],
        [
          "Organic",
          "filter"
        ],
        [
          "SERP Features",
          "filter"
        ],
        [
          "descending",
          "filter"
        ],
        [
          "Row action (repeated)",
          "inspect-control"
        ],
        [
          "Open full keywords report",
          "open-workspace"
        ],
        [
          "New",
          "filter"
        ],
        [
          "Lost",
          "filter"
        ],
        [
          "Improved",
          "filter"
        ],
        [
          "Declined",
          "filter"
        ],
        [
          "AI Overview",
          "inspect-control"
        ],
        [
          "Image pack",
          "inspect-control"
        ],
        [
          "Featured video",
          "inspect-control"
        ],
        [
          "SERP Features: 0 selected",
          "filter"
        ],
        [
          "Open full SERP Features report",
          "open-workspace"
        ],
        [
          "Open full Subdomains report",
          "open-workspace"
        ],
        [
          "Open full Competitors report",
          "open-workspace"
        ]
      ],
      "navVariant": 2,
      "zones": [
        "Target and capture window",
        "Position buckets, traffic and trend",
        "Top terms and competitor previews"
      ]
    },
    {
      "id": 8,
      "title": "Top Pages",
      "capture": "seo/competitive analysis/top pages/samatoos.ir_ Top Pages.html",
      "sha256": "5d6692105f755dfce57b1e2ef40c22ce3d5d4921819e89815d9ad1c521ded766",
      "grade": "Observed table with results gate",
      "witness": "All Pages 13",
      "job": "Identify which competitor URLs account for most estimated visibility.",
      "data": "Add a competitor keyword-to-landing-page index and a dated attribution policy. DS can analyze owned page metrics.",
      "test": "A page with 25 estimated visits out of 31 shows about 80.6% share. Do not derive exact totals from rounded rows.",
      "columns": [
        "Source",
        "URL",
        "Traffic",
        "Traffic Diff.",
        "Traffic %",
        "Keywords",
        "LLM Prompts",
        "Ref. Domains",
        "Top Keyword",
        "Intent"
      ],
      "controls": [
        [
          "Send feedback",
          "access"
        ],
        [
          "Export Pages report to PDF",
          "export"
        ],
        [
          "US",
          "change-scope"
        ],
        [
          "UK",
          "change-scope"
        ],
        [
          "DE",
          "change-scope"
        ],
        [
          "Select option",
          "inspect-control"
        ],
        [
          "6M",
          "change-scope"
        ],
        [
          "1Y",
          "change-scope"
        ],
        [
          "2Y",
          "change-scope"
        ],
        [
          "All time",
          "change-scope"
        ],
        [
          "Export organic pages data",
          "export"
        ],
        [
          "Filter by URL",
          "filter"
        ],
        [
          "Filter",
          "filter"
        ],
        [
          "All URLs",
          "filter"
        ],
        [
          "New",
          "filter"
        ],
        [
          "Lost",
          "filter"
        ],
        [
          "Source",
          "inspect-control"
        ],
        [
          "Select advanced filters",
          "filter"
        ],
        [
          "descending",
          "filter"
        ],
        [
          "Row action (repeated)",
          "inspect-control"
        ]
      ],
      "navVariant": 1,
      "zones": [
        "Target, database and time period",
        "Traffic and ranked-page trends",
        "URL rows with keyword counts and change"
      ]
    },
    {
      "id": 9,
      "title": "SEO Content Template",
      "capture": "seo/content ideas/seo content template/SEO Content Template_ Generate SEO Content Briefs with Ease.html",
      "sha256": "332904953d69e010ac1d24b5d71101c4c901e75fd3060705f410765a4b1c7b02",
      "grade": "Observed recommendations",
      "witness": "Google top 10 rivals",
      "job": "Derive writing recommendations from the result pages for a target query.",
      "data": "Add an explicit reference set by market, content extraction and evidence-backed recommendation statistics.",
      "test": "Every proposed length or topic points to the sampled pages and excludes pages where extraction failed.",
      "columns": [],
      "controls": [
        [
          "Yes",
          "inspect-control"
        ],
        [
          "No",
          "inspect-control"
        ],
        [
          "Ask me later",
          "local-ui"
        ],
        [
          "Send feedback",
          "access"
        ],
        [
          "SEO Recommendations",
          "open-workspace"
        ],
        [
          "Real-time Content Check",
          "open-workspace"
        ],
        [
          "Export to DOC",
          "export"
        ],
        [
          "Select location",
          "change-scope"
        ],
        [
          "Show all rivals (2 keywords)",
          "detail"
        ],
        [
          "اتوماسیون اداری",
          "inspect-control"
        ],
        [
          "نرم افزار bpms",
          "inspect-control"
        ],
        [
          "Show more (157 occurrences)",
          "detail"
        ],
        [
          "Show more (241 occurrences)",
          "detail"
        ]
      ],
      "navVariant": 1,
      "zones": [
        "Target keywords, market and device",
        "Recommendations and cited competitor pages",
        "Term, readability and structure suggestions with export"
      ]
    },
    {
      "id": 10,
      "title": "Writing Assistant editor",
      "capture": "seo/content ideas/seo writing assitant/analyze my text/SEO Writing Assistant_ SEO Writing Tool for Optimized Content.html",
      "sha256": "2f3019eed31da30e757a609ce5a3650cb26e74150d87c30b8e87d120f715e115",
      "grade": "Empty editor",
      "witness": "0/0",
      "job": "Evaluate a draft against selected keywords and audience.",
      "data": "Requires editable draft storage, revision history and calibrated language-specific checks. Quality in Persian needs human labels.",
      "test": "An empty draft yields no evaluated checks. Replacing a draft updates its findings and preserves the keyword and location settings.",
      "columns": [],
      "controls": [
        [
          "Send feedback",
          "access"
        ],
        [
          "Add first level heading",
          "editor"
        ],
        [
          "Add second level heading",
          "editor"
        ],
        [
          "Add third level heading",
          "editor"
        ],
        [
          "Apply bold",
          "editor"
        ],
        [
          "Apply italic",
          "editor"
        ],
        [
          "Add numbered list",
          "editor"
        ],
        [
          "Add bulleted list",
          "editor"
        ],
        [
          "Add link",
          "editor"
        ],
        [
          "Add image",
          "editor"
        ],
        [
          "Clear formatting",
          "editor"
        ],
        [
          "Highlight text issues. Issues highlighted: 0 out of 0",
          "editor"
        ],
        [
          "Import text from web",
          "editor"
        ],
        [
          "Show suggestions menu",
          "editor"
        ],
        [
          "Enter keywords separated by commas",
          "editor"
        ],
        [
          "United States (Desktop)",
          "change-scope"
        ],
        [
          "Get recommendations",
          "refresh"
        ]
      ],
      "navVariant": 1,
      "zones": [
        "Draft input and target market",
        "Editable text and passage-level highlights",
        "Recommendation sidebar; empty editor in capture"
      ]
    },
    {
      "id": 11,
      "title": "Writing Assistant entry",
      "capture": "seo/content ideas/seo writing assitant/SEO Writing Assistant_ SEO Writing Tool for Optimized Content.html",
      "sha256": "d0d6584d5980b21ebdc85b6d00bc0e35ec25e4ffd5fcd2fe88280d0716be50d3",
      "grade": "Landing",
      "witness": "Analyze my text",
      "job": "Open an editor for SEO, readability, tone and originality review.",
      "data": "Landing copy describes these features. A verified text-analysis service and assessment rubric are needed.",
      "test": "An uploaded Persian draft retains its punctuation, half-spaces and line breaks when saved and reopened.",
      "columns": [],
      "controls": [
        [
          "Make your copy more SEO-friendly",
          "inspect-control"
        ],
        [
          "Improve readability and engagement",
          "inspect-control"
        ],
        [
          "Maintain a consistent tone of voice",
          "inspect-control"
        ],
        [
          "Check your copy for plagiarism",
          "inspect-control"
        ],
        [
          "Slide 1",
          "local-ui"
        ],
        [
          "Slide 2",
          "local-ui"
        ],
        [
          "Slide 3",
          "local-ui"
        ],
        [
          "Slide 4",
          "local-ui"
        ],
        [
          "Previous slide",
          "local-ui"
        ],
        [
          "Next slide",
          "local-ui"
        ]
      ],
      "navVariant": 1,
      "zones": [
        "Tool introduction",
        "Start analysis action",
        "Draft or imported-text setup"
      ]
    },
    {
      "id": 12,
      "title": "Topic Research results",
      "capture": "seo/content ideas/topic research/results/Topic Research_ Topic Finder Tool for Finding Content Ideas.html",
      "sha256": "07c2be0d726f395e321740d83159fef12fa5ff97acb3559135334462ee4ca464",
      "grade": "Observed cards",
      "witness": "Related searches 8",
      "job": "Review topic cards, headings and related searches for a query.",
      "data": "DS clusters selected SERP rows and imports questions. Add discovery plus a reproducible calculation for volume or trending tags.",
      "test": "Every displayed headline traces to an observed source, and every volume retains provider and market.",
      "columns": [],
      "controls": [
        [
          "Yes",
          "inspect-control"
        ],
        [
          "No",
          "inspect-control"
        ],
        [
          "Ask me later",
          "local-ui"
        ],
        [
          "Send feedback",
          "access"
        ],
        [
          "Export topic to XLSX",
          "export"
        ],
        [
          "Create AI Content",
          "editor"
        ],
        [
          "Content Ideas",
          "open-workspace"
        ],
        [
          "Favorite Ideas",
          "open-workspace"
        ],
        [
          "Enter topic",
          "change-scope"
        ],
        [
          "Select location",
          "change-scope"
        ],
        [
          "Enter domain",
          "change-scope"
        ],
        [
          "Get content ideas",
          "refresh"
        ],
        [
          "Cards",
          "open-workspace"
        ],
        [
          "Explorer",
          "open-workspace"
        ],
        [
          "Overview",
          "open-workspace"
        ],
        [
          "Mind Map",
          "open-workspace"
        ],
        [
          "Select option",
          "inspect-control"
        ],
        [
          "Show more",
          "detail"
        ],
        [
          "Hide ideas",
          "local-ui"
        ]
      ],
      "navVariant": 1,
      "zones": [
        "Seed, country and output selection",
        "Topic cards and favorite ideas",
        "Card detail with headlines and questions"
      ]
    },
    {
      "id": 13,
      "title": "Topic Research entry",
      "capture": "seo/content ideas/topic research/Topic Research_ Topic Finder Tool for Finding Content Ideas.html",
      "sha256": "e7618fe5837c6c85a058ff116c38cecb3bab23982a717b65492c68bead124102",
      "grade": "Landing",
      "witness": "Get content ideas",
      "job": "Submit a topic, optional domain and market for idea discovery.",
      "data": "Requires a source of candidate topics, collection states and an exportable evidence set.",
      "test": "The same seed submitted under two markets creates distinct runs even when their topic labels match.",
      "columns": [],
      "controls": [
        [
          "Enter topic",
          "change-scope"
        ],
        [
          "Select location",
          "change-scope"
        ],
        [
          "Enter domain to find content on",
          "change-scope"
        ],
        [
          "Get content ideas",
          "refresh"
        ],
        [
          "Collect content ideas",
          "refresh"
        ]
      ],
      "navVariant": 1,
      "zones": [
        "Seed and location form",
        "Start topic research",
        "Suggested topics and onboarding"
      ]
    },
    {
      "id": 14,
      "title": "On Page SEO Checker",
      "capture": "seo/extra/on page seo checker/On Page SEO Checker.html",
      "sha256": "c0fa845eea7543882456ca31791559aacec66ed5e7bfb83c459111f17a7de77b",
      "grade": "Landing",
      "witness": "Get ideas",
      "job": "Prioritize page-level fixes with evidence from competitors.",
      "data": "Combine DS audit findings, same-SERP page comparisons, GSC opportunity and review decisions with a reason for each ranking.",
      "test": "A candidate comparison must share both query and capture context. Unknown crawl evidence stays visible.",
      "columns": [],
      "controls": [
        [
          "Enter domain",
          "change-scope"
        ],
        [
          "Get ideas",
          "refresh"
        ]
      ],
      "navVariant": 3,
      "zones": [
        "Setup or existing project selection",
        "Landing-page and target-keyword entry",
        "Idea groups and benchmark drill-down to specify from manual"
      ]
    },
    {
      "id": 15,
      "title": "Semrush Rank",
      "capture": "seo/extra/semrush rank/Semrush Rank_ Check the Best Domains by SEO Metrics.html",
      "sha256": "1687cd40a9c3c65dde8af8b2e21e1334bf64ffbe686d08904c5b7b27e7ebfaa8",
      "grade": "Observed league table",
      "witness": "43,203,026",
      "job": "Rank domains by regional search visibility and inspect movers.",
      "data": "A consistent market-wide domain population, estimated traffic and historical snapshots are prerequisites.",
      "test": "Tie handling is deterministic. Coverage drift triggers a series annotation when a domain changes rank.",
      "columns": [
        "Rank",
        "Domain",
        "SE Keywords",
        "SE Traffic",
        "Costs (USD)",
        "Paid Keywords",
        "Paid Traffic",
        "Paid Traffic Price (USD)"
      ],
      "controls": [
        [
          "Send feedback",
          "access"
        ],
        [
          "United States",
          "change-scope"
        ],
        [
          "Select device",
          "change-scope"
        ],
        [
          "Select time period",
          "change-scope"
        ],
        [
          "Rank",
          "inspect-control"
        ],
        [
          "Winners & Losers",
          "filter"
        ],
        [
          "Export",
          "export"
        ],
        [
          "Row action (repeated)",
          "inspect-control"
        ]
      ],
      "navVariant": 3,
      "zones": [
        "Market, device and historical date",
        "Rank and winners/losers selector",
        "Domain league table and estimated traffic"
      ]
    },
    {
      "id": 16,
      "title": "Sensor",
      "capture": "seo/extra/sensor/overview/Semrush Sensor - Google's rank and algorithm tracking tool.html",
      "sha256": "f8942eeb238db1c00b941b1cf85e524e11e93d5bb11f6a4d4d8b4445fb5a7b53",
      "grade": "Observed index",
      "witness": "Normal range 3.7",
      "job": "Track widespread search-result volatility for a benchmark panel.",
      "data": "Needs a fixed, stratified panel, repeated captures, comparison statistic and baseline by country, device and vertical.",
      "test": "An unchanged panel yields zero raw movement. A collection outage reduces panel coverage without creating a volatility spike.",
      "columns": [],
      "controls": [
        [
          "Send feedback",
          "access"
        ],
        [
          "Subscribe to notifications",
          "preferences"
        ],
        [
          "Overview",
          "open-workspace"
        ],
        [
          "Personal Score",
          "open-workspace"
        ],
        [
          "Deviations",
          "open-workspace"
        ],
        [
          "Winners & Losers",
          "filter"
        ],
        [
          "Select country",
          "change-scope"
        ],
        [
          "Desktop",
          "change-scope"
        ],
        [
          "Mobile",
          "change-scope"
        ],
        [
          "Open menu",
          "local-ui"
        ],
        [
          "Share",
          "inspect-control"
        ]
      ],
      "navVariant": 3,
      "zones": [
        "Country, category and device controls",
        "Volatility score and dated trend",
        "Categories, affected terms and winners/losers"
      ]
    },
    {
      "id": 17,
      "title": "Keyword Magic · all keywords",
      "capture": "seo/keyword research/keyword magic tool/all keywords/اتوماسیون اداری_ Keyword Magic Tool.html",
      "sha256": "83dcf4ad2e8c3ca67cf183f4590ba893cda36813e1ec9694ff37af860457b2ef",
      "grade": "Observed table with results gate",
      "witness": "All keywords: 831",
      "job": "Explore seed-related ideas and filter by metrics or lexical group.",
      "data": "DS imports query rows. Add an expansion corpus, documented match rules, Persian segmentation and metric enrichment.",
      "test": "In this capture the all-keywords total is 831. Show the returned row count separately from that provider total.",
      "columns": [
        "Select all keywords",
        "Keyword",
        "Intent",
        "Relevance",
        "Related %",
        "Volume",
        "Trend",
        "Pot. Traffic",
        "PKD %",
        "KD %",
        "CPC (USD)",
        "Com.",
        "SERP Features",
        "Results",
        "Updated"
      ],
      "controls": [
        [
          "Send feedback",
          "access"
        ],
        [
          "Select country United States",
          "change-scope"
        ],
        [
          "All",
          "filter"
        ],
        [
          "Questions",
          "filter"
        ],
        [
          "All Keywords",
          "filter"
        ],
        [
          "Broad Match",
          "filter"
        ],
        [
          "Phrase Match",
          "filter"
        ],
        [
          "Exact Match",
          "filter"
        ],
        [
          "Related",
          "filter"
        ],
        [
          "Select language",
          "change-scope"
        ],
        [
          "Enter domain for personalized data",
          "change-scope"
        ],
        [
          "Select volume",
          "filter"
        ],
        [
          "Select keyword difficulty",
          "filter"
        ],
        [
          "Select search intent",
          "filter"
        ],
        [
          "Select cost per click",
          "filter"
        ],
        [
          "Include keywords",
          "filter"
        ],
        [
          "Exclude keywords",
          "filter"
        ],
        [
          "Advanced filters",
          "filter"
        ],
        [
          "By number",
          "filter"
        ],
        [
          "By volume",
          "filter"
        ],
        [
          "Explore {keyword group} with count",
          "detail"
        ],
        [
          "Expand {keyword group}",
          "detail"
        ],
        [
          "Exclude {keyword group} from results",
          "filter"
        ],
        [
          "Show more groups",
          "detail"
        ],
        [
          "Send keywords",
          "transfer"
        ],
        [
          "Update metrics",
          "refresh"
        ],
        [
          "Manage columns 7/10",
          "columns"
        ],
        [
          "Export keywords",
          "export"
        ],
        [
          "Deselect all keywords",
          "select"
        ],
        [
          "Copy selected keywords to clipboard",
          "copy"
        ],
        [
          "Row action (repeated)",
          "inspect-control"
        ],
        [
          "See plans and pricing",
          "access"
        ]
      ],
      "navVariant": 1,
      "zones": [
        "Seed, database and match-mode strip",
        "Keyword groups and inclusion filters",
        "All keyword results and bulk selection"
      ]
    },
    {
      "id": 18,
      "title": "Keyword Magic · broad match",
      "capture": "seo/keyword research/keyword magic tool/broad match/اتوماسیون اداری_ Keyword Magic Tool.html",
      "sha256": "d35257afb5fc8086b2ea1f81f8b649eb16ecf3fa739012ae7d2a697142100333",
      "grade": "Observed table with results gate",
      "witness": "All keywords: 827",
      "job": "Find broader terms using the seed’s lexical components.",
      "data": "Add a market-specific candidate inventory and a documented expansion rule. Preserve original and normalized Persian forms.",
      "test": "Given a golden set with separated or reordered seed tokens, expected membership is explicit for each supported language.",
      "columns": [
        "Select all keywords",
        "Keyword",
        "Intent",
        "Relevance",
        "Related %",
        "Volume",
        "Trend",
        "Pot. Traffic",
        "PKD %",
        "KD %",
        "CPC (USD)",
        "Com.",
        "SERP Features",
        "Results",
        "Updated"
      ],
      "controls": [
        [
          "Send feedback",
          "access"
        ],
        [
          "Select country United States",
          "change-scope"
        ],
        [
          "All",
          "filter"
        ],
        [
          "Questions",
          "filter"
        ],
        [
          "All Keywords",
          "filter"
        ],
        [
          "Broad Match",
          "filter"
        ],
        [
          "Phrase Match",
          "filter"
        ],
        [
          "Exact Match",
          "filter"
        ],
        [
          "Related",
          "filter"
        ],
        [
          "Select language",
          "change-scope"
        ],
        [
          "Enter domain for personalized data",
          "change-scope"
        ],
        [
          "Select volume",
          "filter"
        ],
        [
          "Select keyword difficulty",
          "filter"
        ],
        [
          "Select search intent",
          "filter"
        ],
        [
          "Select cost per click",
          "filter"
        ],
        [
          "Include keywords",
          "filter"
        ],
        [
          "Exclude keywords",
          "filter"
        ],
        [
          "Advanced filters",
          "filter"
        ],
        [
          "By number",
          "filter"
        ],
        [
          "By volume",
          "filter"
        ],
        [
          "Explore {keyword group} with count",
          "detail"
        ],
        [
          "Expand {keyword group}",
          "detail"
        ],
        [
          "Exclude {keyword group} from results",
          "filter"
        ],
        [
          "Show more groups",
          "detail"
        ],
        [
          "Send keywords",
          "transfer"
        ],
        [
          "Update metrics",
          "refresh"
        ],
        [
          "Manage columns 7/10",
          "columns"
        ],
        [
          "Export keywords",
          "export"
        ],
        [
          "Deselect all keywords",
          "select"
        ],
        [
          "Copy selected keywords to clipboard",
          "copy"
        ],
        [
          "Row action (repeated)",
          "inspect-control"
        ],
        [
          "See plans and pricing",
          "access"
        ]
      ],
      "navVariant": 1,
      "zones": [
        "Seed, broad match and market",
        "Token groups and filters",
        "Broad-match terms, counts and total volume"
      ]
    },
    {
      "id": 19,
      "title": "Keyword Magic · exact match",
      "capture": "seo/keyword research/keyword magic tool/exact match/اتوماسیون اداری_ Keyword Magic Tool.html",
      "sha256": "0cdaff79efefc435f73248ce003ca90969116dbf77cfc6528ddad2e5109254b3",
      "grade": "Observed table with results gate",
      "witness": "All keywords: 823",
      "job": "Narrow results using the exact-match filter.",
      "data": "Implement and label phrase ordering, token boundaries, half-space folding and inflection choices; the capture reveals no algorithm.",
      "test": "Lock a Persian fixture containing adjacent words, reordered words and longer phrases. Distinguish 823 provider results from visible rows.",
      "columns": [
        "Select all keywords",
        "Keyword",
        "Intent",
        "Relevance",
        "Related %",
        "Volume",
        "Trend",
        "Pot. Traffic",
        "PKD %",
        "KD %",
        "CPC (USD)",
        "Com.",
        "SERP Features",
        "Results",
        "Updated"
      ],
      "controls": [
        [
          "Send feedback",
          "access"
        ],
        [
          "Select country United States",
          "change-scope"
        ],
        [
          "All",
          "filter"
        ],
        [
          "Questions",
          "filter"
        ],
        [
          "All Keywords",
          "filter"
        ],
        [
          "Broad Match",
          "filter"
        ],
        [
          "Phrase Match",
          "filter"
        ],
        [
          "Exact Match",
          "filter"
        ],
        [
          "Related",
          "filter"
        ],
        [
          "Select language",
          "change-scope"
        ],
        [
          "Enter domain for personalized data",
          "change-scope"
        ],
        [
          "Select volume",
          "filter"
        ],
        [
          "Select keyword difficulty",
          "filter"
        ],
        [
          "Select search intent",
          "filter"
        ],
        [
          "Select cost per click",
          "filter"
        ],
        [
          "Include keywords",
          "filter"
        ],
        [
          "Exclude keywords",
          "filter"
        ],
        [
          "Advanced filters",
          "filter"
        ],
        [
          "By number",
          "filter"
        ],
        [
          "By volume",
          "filter"
        ],
        [
          "Explore {keyword group} with count",
          "detail"
        ],
        [
          "Expand {keyword group}",
          "detail"
        ],
        [
          "Exclude {keyword group} from results",
          "filter"
        ],
        [
          "Show more groups",
          "detail"
        ],
        [
          "Send keywords",
          "transfer"
        ],
        [
          "Update metrics",
          "refresh"
        ],
        [
          "Manage columns 7/10",
          "columns"
        ],
        [
          "Export keywords",
          "export"
        ],
        [
          "Deselect all keywords",
          "select"
        ],
        [
          "Copy selected keywords to clipboard",
          "copy"
        ],
        [
          "Row action (repeated)",
          "inspect-control"
        ],
        [
          "See plans and pricing",
          "access"
        ]
      ],
      "navVariant": 1,
      "zones": [
        "Seed, exact match and market",
        "Keyword groups and filters",
        "Exact-match rows and bulk actions"
      ]
    },
    {
      "id": 20,
      "title": "Keyword Magic 2.0 · bulk",
      "capture": "seo/keyword research/keyword magic tool 2.0/bulk analysis/Keyword Magic Tool 2.0_ Find keywords and AI prompts for any topic.html",
      "sha256": "174916f2c5ba12ce28e8818d20d9cd465acb5fcf85719e8154fdf4a4e984a352",
      "grade": "Observed rows with results gate",
      "witness": "4 /100",
      "job": "Enrich a submitted batch with metrics and SERP features.",
      "data": "Add batch metering, provider null reasons and a persistent mapping from normalized output to input line.",
      "test": "Four submitted lines remain four traceable requests even when only two results are visibly populated.",
      "columns": [
        "Keyword",
        "Volume",
        "Trend",
        "KD %",
        "Intent",
        "SERP Features",
        "CPC (USD)",
        "Results"
      ],
      "controls": [
        [
          "Send feedback",
          "access"
        ],
        [
          "Select option",
          "inspect-control"
        ],
        [
          "Analyze",
          "refresh"
        ],
        [
          "Clear all",
          "filter"
        ],
        [
          "Save keywords",
          "saved-list"
        ],
        [
          "Export",
          "export"
        ],
        [
          "All items",
          "filter"
        ],
        [
          "descending",
          "filter"
        ],
        [
          "Row action (repeated)",
          "inspect-control"
        ]
      ],
      "navVariant": 1,
      "zones": [
        "Bulk terms and market",
        "Request limits and result availability",
        "Bulk metric rows and export"
      ]
    },
    {
      "id": 21,
      "title": "Keyword Magic 2.0 · topics",
      "capture": "seo/keyword research/keyword magic tool 2.0/overview and research/Keyword Magic Tool 2.0_ Find keywords and AI prompts for any topic.html",
      "sha256": "456f5279e82126a99dd7ccf0a510ef6102001d78893351fb049b6e075a6b98dc",
      "grade": "Observed topic summary",
      "witness": "Keywords 828",
      "job": "Navigate semantically grouped queries and AI prompts.",
      "data": "Requires distinct query and prompt collections, source-aware topic assignments and separate volume definitions.",
      "test": "828 keywords and two prompts retain separate denominators. Never sum search and AI figures without a declared metric.",
      "columns": [
        "Keyword",
        "Relevance",
        "Volume",
        "Intent",
        "KD %",
        "SERP Features"
      ],
      "controls": [
        [
          "Send feedback",
          "access"
        ],
        [
          "Select option",
          "inspect-control"
        ],
        [
          "View details",
          "detail"
        ],
        [
          "View topics",
          "detail"
        ],
        [
          "Numeric value or page selector",
          "inspect-control"
        ],
        [
          "Close notification",
          "local-ui"
        ],
        [
          "Keywords 82.1K Including synonyms and questions",
          "inspect-control"
        ],
        [
          "Prompts 2.2K Related AI queries",
          "inspect-control"
        ],
        [
          "Sort topics by",
          "filter"
        ],
        [
          "Collapse all topics",
          "detail"
        ],
        [
          "All 82.1K",
          "filter"
        ],
        [
          "business & productivity software 828",
          "inspect-control"
        ],
        [
          "سامانههای امور اداری",
          "inspect-control"
        ],
        [
          "enterprise resource planning (erp) 337",
          "inspect-control"
        ],
        [
          "employee portals 580",
          "inspect-control"
        ],
        [
          "forms, guides & templates 1.3K",
          "inspect-control"
        ],
        [
          "accounting & financial software 2K",
          "inspect-control"
        ],
        [
          "vocational & continuing education 4K",
          "inspect-control"
        ],
        [
          "computer science 277",
          "inspect-control"
        ],
        [
          "web apps & online tools 1.9K",
          "inspect-control"
        ],
        [
          "self service portals 195",
          "inspect-control"
        ],
        [
          "technology news 241",
          "inspect-control"
        ],
        [
          "Get free trial",
          "access"
        ],
        [
          "Save keywords",
          "saved-list"
        ],
        [
          "Export",
          "export"
        ],
        [
          "Filter",
          "filter"
        ],
        [
          "Search",
          "refresh"
        ],
        [
          "All",
          "filter"
        ],
        [
          "Questions",
          "filter"
        ],
        [
          "Volume",
          "inspect-control"
        ],
        [
          "KD %",
          "inspect-control"
        ],
        [
          "Add filter",
          "filter"
        ],
        [
          "All items",
          "filter"
        ],
        [
          "descending",
          "filter"
        ],
        [
          "Row action (repeated)",
          "inspect-control"
        ]
      ],
      "navVariant": 1,
      "zones": [
        "Seed and market",
        "Topic/subtopic tree, summary and keyword/prompt modes",
        "Scoped result rows and save action"
      ]
    },
    {
      "id": 22,
      "title": "Keyword Overview",
      "capture": "seo/keyword research/keyword overview/اتوماسیون اداری_ Overview, Keyword Overview.html",
      "sha256": "9d190c8388aaa0e6b4b98800ebb726fb140901aab32e68edc130c684475b58da",
      "grade": "Observed metrics and SERP",
      "witness": "Global Volume",
      "job": "Inspect regional volume, difficulty, intent, competitors and SERP features for one query.",
      "data": "Add a live metric adapter and raw result snapshots with geographic and device context. DS already accepts SERP inputs.",
      "test": "The saved Persian query shows US volume 50 and global 470. Preserve both with market, date and units.",
      "columns": [
        "Keywords",
        "Volume",
        "KD %",
        "Position on SERP",
        "URL",
        "Page AS",
        "Ref. Domains",
        "Backlinks",
        "Search Traffic",
        "URL Keywords"
      ],
      "controls": [
        [
          "Send feedback",
          "access"
        ],
        [
          "Save to keyword list",
          "saved-list"
        ],
        [
          "United States",
          "change-scope"
        ],
        [
          "Desktop",
          "change-scope"
        ],
        [
          "Dec 9, 2026",
          "change-scope"
        ],
        [
          "Enter domain",
          "change-scope"
        ],
        [
          "Select location",
          "change-scope"
        ],
        [
          "Update metrics",
          "refresh"
        ],
        [
          "Export to PDF",
          "export"
        ],
        [
          "Germany",
          "change-scope"
        ],
        [
          "Volume 19.1%",
          "detail"
        ],
        [
          "Numeric value or page selector",
          "inspect-control"
        ],
        [
          "Volume 10.6%",
          "detail"
        ],
        [
          "Australia",
          "change-scope"
        ],
        [
          "Volume 4.3%",
          "detail"
        ],
        [
          "Belgium",
          "change-scope"
        ],
        [
          "Brazil",
          "change-scope"
        ],
        [
          "Canada",
          "change-scope"
        ],
        [
          "Volume 53.2%",
          "detail"
        ],
        [
          "Informational",
          "inspect-control"
        ],
        [
          "Domain",
          "change-scope"
        ],
        [
          "URL",
          "change-scope"
        ],
        [
          "Export",
          "export"
        ],
        [
          "Get metrics",
          "refresh"
        ]
      ],
      "navVariant": 1,
      "zones": [
        "Keyword and effective market/device/date",
        "National versus global demand, intent and keyword ideas",
        "Dated organic slots and SERP features"
      ]
    },
    {
      "id": 23,
      "title": "Keyword Overview · bulk",
      "capture": "seo/keyword research/keyword overview bulk analysis/اتوماسیون اداری_ Bulk, Keyword Overview.html",
      "sha256": "12082dab19a9cb0bf9d8aee4d3c0f2320f1042f05c0ce0e6e9d61a9f4fecc43d",
      "grade": "Observed rows with results gate",
      "witness": "Bulk Keyword Analysis 5",
      "job": "Get multiple keywords’ metrics and forward selections to another workflow.",
      "data": "Add batch lookup, stable line identity, usage limits and unavailable states.",
      "test": "Preserve all five submitted strings, mark hidden or absent rows, and distinguish unavailable CPC from numeric zero.",
      "columns": [
        "Select keywords",
        "Keyword",
        "Intent",
        "Volume",
        "Trend",
        "Pot. Traffic",
        "PKD %",
        "KD %",
        "CPC (USD)",
        "Com.",
        "SERP Features",
        "Results",
        "Updated"
      ],
      "controls": [
        [
          "Send feedback",
          "access"
        ],
        [
          "Save to keyword list",
          "saved-list"
        ],
        [
          "United States",
          "change-scope"
        ],
        [
          "Enter domain",
          "change-scope"
        ],
        [
          "Keywords",
          "inspect-control"
        ],
        [
          "Clear all",
          "filter"
        ],
        [
          "Analyze",
          "refresh"
        ],
        [
          "Send keywords",
          "transfer"
        ],
        [
          "Update metrics",
          "refresh"
        ],
        [
          "Manage columns",
          "columns"
        ],
        [
          "Export",
          "export"
        ],
        [
          "Deselect all",
          "select"
        ],
        [
          "Copy",
          "copy"
        ],
        [
          "Row action (repeated)",
          "inspect-control"
        ]
      ],
      "navVariant": 1,
      "zones": [
        "Bulk keyword input and market",
        "Summary and selected keyword actions",
        "Comparable metrics by term"
      ]
    },
    {
      "id": 24,
      "title": "Keyword Strategy Builder · table",
      "capture": "seo/keyword research/keyword strategy builder/table/buy bicycle_ Keyword Strategy Builder.html",
      "sha256": "9e30fad8b64f93e89216f5d3a0fd971a6b7a31b9f7873725126e8a8b982b5f47",
      "grade": "Observed example project",
      "witness": "5,503",
      "job": "Manage a keyword plan with topics, tags, page, volume and intent.",
      "data": "DS creates a keyword map. Add durable list membership, editable assignments, source snapshots and enrichment.",
      "test": "A keyword present in two planning groups counts once in a distinct-query total. Export retains both memberships.",
      "columns": [
        "Keyword",
        "Intent",
        "Topic",
        "Page",
        "Volume",
        "Trend",
        "Click Potential",
        "KD %",
        "CPC (USD)",
        "Com. Density",
        "SF",
        "Top Comp.",
        "Updated"
      ],
      "controls": [
        [
          "Get free trial",
          "access"
        ],
        [
          "Back",
          "open-workspace"
        ],
        [
          "buy bicycle list",
          "inspect-control"
        ],
        [
          "Share",
          "inspect-control"
        ],
        [
          "Add keywords",
          "saved-list"
        ],
        [
          "Open 5 seed keywords",
          "detail"
        ],
        [
          "Filter by keyword",
          "filter"
        ],
        [
          "Filter by entered keyword",
          "filter"
        ],
        [
          "Databases",
          "change-scope"
        ],
        [
          "Tags",
          "filter"
        ],
        [
          "Volume",
          "inspect-control"
        ],
        [
          "KD %",
          "inspect-control"
        ],
        [
          "Intent",
          "filter"
        ],
        [
          "CPC (USD)",
          "inspect-control"
        ],
        [
          "SERP Features",
          "filter"
        ],
        [
          "Competitive Density",
          "inspect-control"
        ],
        [
          "Click Potential",
          "inspect-control"
        ],
        [
          "Deselect all",
          "select"
        ],
        [
          "Generate content",
          "editor"
        ],
        [
          "Export keywords",
          "export"
        ],
        [
          "Actions",
          "inspect-control"
        ],
        [
          "Select all keywords",
          "select"
        ],
        [
          "descending",
          "filter"
        ],
        [
          "Row action (repeated)",
          "inspect-control"
        ]
      ],
      "navVariant": 1,
      "zones": [
        "Saved plan, seeds and database",
        "Topic, tag, volume and intent filters",
        "Keyword assignments by topic and target page"
      ]
    },
    {
      "id": 25,
      "title": "Keyword Strategy Builder · pages",
      "capture": "seo/keyword research/keyword strategy builder/topics and pages/buy bicycle_ Keyword Strategy Builder.html",
      "sha256": "2356252915645ff3cb510c6552f95e0f3ec4917ba6b6a959dc5ffe129d09050a",
      "grade": "Observed example project",
      "witness": "664 pages",
      "job": "Organize clusters into pillar pages and supporting pages.",
      "data": "Add editable page plans, parent relations and filters for intent/volume/ease. Stored sample is the buy bicycle project.",
      "test": "Moving a keyword to another page updates counts exactly once. An editorial override can survive the next enrichment run.",
      "columns": [
        "Keyword",
        "KD %",
        "Volume",
        "URL (10)",
        "Domain AS"
      ],
      "controls": [
        [
          "Get free trial",
          "access"
        ],
        [
          "Back",
          "open-workspace"
        ],
        [
          "buy bicycle list",
          "inspect-control"
        ],
        [
          "Share",
          "inspect-control"
        ],
        [
          "Add keywords",
          "saved-list"
        ],
        [
          "Open 5 seed keywords",
          "detail"
        ],
        [
          "How to work with data",
          "access"
        ],
        [
          "Export",
          "export"
        ],
        [
          "Best for Strategy 108 Relevance, low KD%, high Volume, non-navigational intents.",
          "filter"
        ],
        [
          "Quick Conversions 524 Commercial, Transactional intents.",
          "filter"
        ],
        [
          "More Potential Traffic 330 Highest Volume.",
          "filter"
        ],
        [
          "All Pages 664",
          "filter"
        ],
        [
          "Structure",
          "open-workspace"
        ],
        [
          "List",
          "open-workspace"
        ],
        [
          "Filter by keyword",
          "filter"
        ],
        [
          "Filter by entered keyword",
          "filter"
        ],
        [
          "+ Add filters",
          "filter"
        ],
        [
          "Export keywords",
          "export"
        ],
        [
          "Actions",
          "inspect-control"
        ],
        [
          "Collapse all topics",
          "detail"
        ],
        [
          "Hide all pages for {topic}",
          "detail"
        ],
        [
          "Pillar page",
          "inspect-control"
        ],
        [
          "Show all keywords for {topic}",
          "detail"
        ],
        [
          "Select {topic}",
          "select"
        ],
        [
          "Generate content",
          "editor"
        ],
        [
          "descending",
          "filter"
        ],
        [
          "Row action (repeated)",
          "inspect-control"
        ],
        [
          "Site links",
          "detail"
        ],
        [
          "Reviews",
          "inspect-control"
        ],
        [
          "Video",
          "inspect-control"
        ],
        [
          "People also ask",
          "inspect-control"
        ],
        [
          "Popular products",
          "inspect-control"
        ],
        [
          "Related searches",
          "inspect-control"
        ],
        [
          "Discussions and forums",
          "inspect-control"
        ],
        [
          "View all",
          "detail"
        ],
        [
          "Subpages:",
          "inspect-control"
        ],
        [
          "High potential",
          "inspect-control"
        ],
        [
          "+1 more",
          "inspect-control"
        ],
        [
          "High relevance",
          "inspect-control"
        ],
        [
          "Show more",
          "detail"
        ],
        [
          "Questions",
          "filter"
        ]
      ],
      "navVariant": 1,
      "zones": [
        "Seed list, database and plan",
        "Topics and pillar/subpage tree",
        "Selected page keywords and SERP references"
      ]
    },
    {
      "id": 26,
      "title": "Saved Keywords",
      "capture": "seo/keyword research/saved keywords/Saved Keywords.html",
      "sha256": "e311baf6eae03b5e8e7c31fcf30eaba817a4f9a789afe0f9e169359386920a1f",
      "grade": "Landing with trial gate",
      "witness": "Create list manually",
      "job": "Save ideas into reusable lists and push selections to briefs or tracking.",
      "data": "Requires first-class lists and many-to-many membership plus downstream connectors.",
      "test": "Saving the same keyword twice to one list is idempotent. Tracking a list preserves market and device.",
      "columns": [],
      "controls": [
        [
          "Create list manually",
          "saved-list"
        ],
        [
          "Get free trial",
          "access"
        ],
        [
          "What is the Saved Keywords tool?",
          "access"
        ],
        [
          "How can I add keywords to Saved Keywords?",
          "saved-list"
        ],
        [
          "What keyword data is available in Saved Keywords?",
          "access"
        ],
        [
          "How often is keyword data updated?",
          "change-scope"
        ]
      ],
      "navVariant": 1,
      "zones": [
        "Project lists or create/import a list",
        "List membership and tags after setup",
        "Save, move/copy and export; archived view is a landing gate"
      ]
    },
    {
      "id": 27,
      "title": "Backlink Audit · audit",
      "capture": "seo/off-page optimization/backlink audit/audit/samatoos.ir_ Audit, Backlink Audit.html",
      "sha256": "81891785f40b6e2fe5ca47be05cf1d41ce0cc5e4e1f3f6b711e2424488ddd94a",
      "grade": "Observed review screen",
      "witness": "Audit",
      "job": "Triage link evidence and record allowlist, removal and disavow decisions.",
      "data": "DS project review records findings; imported links need marker evidence, distinct statuses and analyst accountability.",
      "test": "A dismissed warning stays attached to the source-to-target edge. A review decision has no external side effect.",
      "columns": [
        "Page Title | Source URL | Target URL 1 - 50 out of 448 domains (total backlinks: 902 )",
        "Anchor",
        "AS",
        "TS",
        "Actions"
      ],
      "controls": [
        [
          "What's new?",
          "access"
        ],
        [
          "Send feedback",
          "access"
        ],
        [
          "Project: samatoos.ir",
          "change-scope"
        ],
        [
          "Rerun campaign",
          "refresh"
        ],
        [
          "Open integrations",
          "preferences"
        ],
        [
          "Export to PDF",
          "export"
        ],
        [
          "Open settings",
          "preferences"
        ],
        [
          "Change report scope from All links: samatoos.ir",
          "change-scope"
        ],
        [
          "Add mailbox",
          "preferences"
        ],
        [
          "Read more about mailbox connection",
          "access"
        ],
        [
          "Overview",
          "open-workspace"
        ],
        [
          "Audit",
          "open-workspace"
        ],
        [
          "Remove",
          "open-workspace"
        ],
        [
          "Disavow",
          "open-workspace"
        ],
        [
          "Lost & Found",
          "open-workspace"
        ],
        [
          "Target Pages",
          "open-workspace"
        ],
        [
          "About",
          "open-workspace"
        ],
        [
          "Hide insights",
          "local-ui"
        ],
        [
          "How to manage toxic backlinks",
          "access"
        ],
        [
          "For review 902",
          "filter"
        ],
        [
          "Whitelist 0",
          "filter"
        ],
        [
          "All links 902",
          "filter"
        ],
        [
          "Domain",
          "change-scope"
        ],
        [
          "URL",
          "change-scope"
        ],
        [
          "Import backlinks",
          "import"
        ],
        [
          "Move backlinks to Whitelist: none selected",
          "link-review"
        ],
        [
          "Move backlinks to the Remove list: none selected",
          "link-review"
        ],
        [
          "Move backlinks to the Disavow list: none selected",
          "link-review"
        ],
        [
          "Select search scope",
          "change-scope"
        ],
        [
          "Search",
          "refresh"
        ],
        [
          "Close advanced filters",
          "filter"
        ],
        [
          "Export to CSV",
          "export"
        ],
        [
          "Toxic markers",
          "filter"
        ],
        [
          "Link attribute",
          "filter"
        ],
        [
          "Toxicity Score",
          "inspect-control"
        ],
        [
          "Anchors",
          "open-workspace"
        ],
        [
          "Category",
          "filter"
        ],
        [
          "Authority Score",
          "inspect-control"
        ],
        [
          "Link type",
          "filter"
        ],
        [
          "Select all backlinks",
          "select"
        ],
        [
          "Select metric",
          "change-scope"
        ],
        [
          "Row action (repeated)",
          "inspect-control"
        ]
      ],
      "navVariant": 3,
      "zones": [
        "Campaign, scope, crawl timestamp",
        "Risk groups and review status filters",
        "Source, target, anchor and review action"
      ]
    },
    {
      "id": 28,
      "title": "Backlink Audit · overview",
      "capture": "seo/off-page optimization/backlink audit/overview/samatoos.ir_ Overview, Backlink Audit.html",
      "sha256": "1ce53611ecce16714893904c13ff06af75c167c8ab9a631a66757aeee69d2100",
      "grade": "Observed campaign summary",
      "witness": "Overall Toxicity Score High",
      "job": "Review campaign coverage, risk markers and integration status.",
      "data": "Requires source-union deduplication, dated campaigns and transparent risk indications. Validate flags against human review.",
      "test": "Two sources identifying one link should show one edge and two sources. Each risk category publishes its denominator.",
      "columns": [
        "Domain",
        "Category",
        "Backlinks",
        "AS",
        "TS",
        "Visits",
        "Referral Traffic",
        "Anchor Text",
        "Domains",
        "Target URL"
      ],
      "controls": [
        [
          "What's new?",
          "access"
        ],
        [
          "Send feedback",
          "access"
        ],
        [
          "Project: samatoos.ir",
          "change-scope"
        ],
        [
          "Rerun campaign",
          "refresh"
        ],
        [
          "Open integrations",
          "preferences"
        ],
        [
          "Export to PDF",
          "export"
        ],
        [
          "Open settings",
          "preferences"
        ],
        [
          "Change report scope from All links: samatoos.ir",
          "change-scope"
        ],
        [
          "Add mailbox",
          "preferences"
        ],
        [
          "Read more about mailbox connection",
          "access"
        ],
        [
          "Overview",
          "open-workspace"
        ],
        [
          "Audit",
          "open-workspace"
        ],
        [
          "Remove",
          "open-workspace"
        ],
        [
          "Disavow",
          "open-workspace"
        ],
        [
          "Lost & Found",
          "open-workspace"
        ],
        [
          "Target Pages",
          "open-workspace"
        ],
        [
          "About",
          "open-workspace"
        ],
        [
          "Previous insights",
          "local-ui"
        ],
        [
          "More insights",
          "local-ui"
        ],
        [
          "Connect GSC",
          "preferences"
        ],
        [
          "Add categories",
          "preferences"
        ],
        [
          "About domain categories",
          "access"
        ],
        [
          "Connect GA",
          "preferences"
        ],
        [
          "Upload CSV",
          "import"
        ],
        [
          "Connect email",
          "preferences"
        ],
        [
          "Schedule rerun",
          "refresh"
        ],
        [
          "Start outreach",
          "link-review"
        ],
        [
          "Overall Toxicity Score",
          "inspect-control"
        ],
        [
          "Authority Score",
          "inspect-control"
        ],
        [
          "Profile Dynamic",
          "inspect-control"
        ],
        [
          "New & Lost Domains",
          "inspect-control"
        ],
        [
          "Domains by Toxicity Score",
          "inspect-control"
        ],
        [
          "Last 3M",
          "change-scope"
        ],
        [
          "Last 12M",
          "change-scope"
        ],
        [
          "See plans and pricing",
          "access"
        ],
        [
          "View full report",
          "detail"
        ],
        [
          "Backlinks to Review",
          "detail"
        ],
        [
          "Backlinks that are not harmful.",
          "inspect-control"
        ],
        [
          "Review backlinks",
          "link-review"
        ],
        [
          "Backlink Removal Requests",
          "inspect-control"
        ],
        [
          "Removed backlinks.",
          "inspect-control"
        ],
        [
          "For Review",
          "filter"
        ],
        [
          "Go to Remove",
          "open-workspace"
        ],
        [
          "Items to Disavow",
          "inspect-control"
        ],
        [
          "New items to disavow. You can export them to your disavow file.",
          "inspect-control"
        ],
        [
          "Items were exported but not uploaded to the Google Disavow Tool.",
          "inspect-control"
        ],
        [
          "Go to Disavow",
          "open-workspace"
        ],
        [
          "descending",
          "filter"
        ],
        [
          "Row action (repeated)",
          "inspect-control"
        ],
        [
          "More domains",
          "detail"
        ],
        [
          "Top Referring Domain Categories",
          "detail"
        ],
        [
          "Open full backlink report",
          "open-workspace"
        ],
        [
          "Referring Domains by Authority Score",
          "inspect-control"
        ],
        [
          "Backlinks by Anchor Type",
          "detail"
        ],
        [
          "Top 100 Anchors",
          "detail"
        ],
        [
          "All types",
          "filter"
        ],
        [
          "Money",
          "inspect-control"
        ],
        [
          "Compound",
          "inspect-control"
        ],
        [
          "Branded",
          "inspect-control"
        ],
        [
          "Other anchor types",
          "inspect-control"
        ],
        [
          "Top 5 Target Pages",
          "detail"
        ],
        [
          "Open full report on target pages",
          "open-workspace"
        ],
        [
          "Backlinks by Link Attributes",
          "detail"
        ],
        [
          "Backlinks by Link Type",
          "detail"
        ],
        [
          "Images that have hyperlinks embedded in them.",
          "inspect-control"
        ]
      ],
      "navVariant": 3,
      "zones": [
        "Campaign and integration state",
        "Backlink audit summary and risk distribution",
        "Review subsets, target pages and category panels"
      ]
    },
    {
      "id": 29,
      "title": "Backlink Audit · about",
      "capture": "seo/off-page optimization/backlink audit/samatoos.ir_ About, Backlink Audit.html",
      "sha256": "29a6e0e3cfc2e2e03894a7a7003c6d857ec3c4e2d2258c645fb62a34a1ffadc2",
      "grade": "Setup and explanatory text",
      "witness": "Checking if referring domains are indexed",
      "job": "Learn campaign stages, connect sources, rerun or export a review list.",
      "data": "This capture advertises actions while the campaign is checking. Introduce campaign state and provenance per connected source.",
      "test": "A campaign in progress shows collected-so-far separately from final results. Export uses only confirmed analyst selections.",
      "columns": [],
      "controls": [
        [
          "What's new?",
          "access"
        ],
        [
          "Send feedback",
          "access"
        ],
        [
          "Project: samatoos.ir",
          "change-scope"
        ],
        [
          "Open integrations",
          "preferences"
        ],
        [
          "Export to PDF",
          "export"
        ],
        [
          "Open settings",
          "preferences"
        ],
        [
          "Overview",
          "open-workspace"
        ],
        [
          "Audit",
          "open-workspace"
        ],
        [
          "Remove",
          "open-workspace"
        ],
        [
          "Disavow",
          "open-workspace"
        ],
        [
          "Lost & Found",
          "open-workspace"
        ],
        [
          "Target Pages",
          "open-workspace"
        ],
        [
          "About",
          "open-workspace"
        ],
        [
          "Connect Google Search Console",
          "preferences"
        ]
      ],
      "navVariant": 3,
      "zones": [
        "Campaign integration setup",
        "Collection status",
        "Method and next steps"
      ]
    },
    {
      "id": 30,
      "title": "Backlink Anchors",
      "capture": "seo/off-page optimization/backlinks/anchors/samatoos.ir_ Anchors, Backlink Analytics _ Semrush.html",
      "sha256": "31c1967d95f28b80041742ffa0fa3e3c3acf3cad6a4a9f4e7a62c45d53a5e80d",
      "grade": "Observed table",
      "witness": "Empty Anchor",
      "job": "Group incoming links by anchor text, domain count and observation dates.",
      "data": "Import anchor text, relation types, source host and timestamps. DS backlink schema accepts source and target URLs.",
      "test": "An empty anchor remains a measured category. Repeated links from one source domain affect link and domain counts differently.",
      "columns": [
        "Anchor Text",
        "Backlinks",
        "Domains",
        "First Seen",
        "Last Seen"
      ],
      "controls": [
        [
          "Send feedback",
          "access"
        ],
        [
          "Export to PDF",
          "export"
        ],
        [
          "Overview",
          "open-workspace"
        ],
        [
          "Backlinks",
          "open-workspace"
        ],
        [
          "Network Graph",
          "open-workspace"
        ],
        [
          "Anchors",
          "open-workspace"
        ],
        [
          "Indexed Pages",
          "open-workspace"
        ],
        [
          "Outbound Domains",
          "open-workspace"
        ],
        [
          "Bulk Analysis",
          "open-workspace"
        ],
        [
          "Export",
          "export"
        ],
        [
          "Filter by anchor",
          "filter"
        ],
        [
          "descending",
          "filter"
        ],
        [
          "Reload page",
          "refresh"
        ]
      ],
      "navVariant": 3,
      "zones": [
        "Target, scope and anchor filters",
        "Anchor counts and referring-domain group",
        "Anchor table and filtered edge detail"
      ]
    },
    {
      "id": 31,
      "title": "Backlink Analytics entry",
      "capture": "seo/off-page optimization/backlinks/Backlink Tool_ Check Backlinks for Any Website _ Semrush.html",
      "sha256": "d6112c8f9b17071a7c62bebbf2a48e20211bbd1573f852e4b1588276648b0b01",
      "grade": "Landing",
      "witness": "Free Backlink Checker",
      "job": "Start a lookup for any supplied URL or domain.",
      "data": "Requires a reverse-link index, scope controls and a provider-backed domain lookup.",
      "test": "Exact URL, prefix and root-domain inputs have explicit scopes; unsupported lookup returns an availability state.",
      "columns": [],
      "controls": [
        [
          "Enter domain or URL",
          "change-scope"
        ],
        [
          "Analyze",
          "refresh"
        ],
        [
          "Is Semrush's backlink checker free to use?",
          "access"
        ],
        [
          "How accurate is Semrush's backlink data?",
          "access"
        ],
        [
          "What metrics does the backlink checker provide?",
          "access"
        ],
        [
          "How often is the backlink data updated?",
          "change-scope"
        ],
        [
          "What is Authority Score and how is it calculated?",
          "access"
        ],
        [
          "Can I check my competitors' backlinks with this tool?",
          "access"
        ],
        [
          "How can I export backlink data from Semrush?",
          "access"
        ],
        [
          "Reload page",
          "refresh"
        ]
      ],
      "navVariant": 3,
      "zones": [
        "Domain or URL input",
        "Analyze target",
        "Checker introduction and access state"
      ]
    },
    {
      "id": 32,
      "title": "Backlinks · all",
      "capture": "seo/off-page optimization/backlinks/backlinks/all/samatoos.ir_ Backlinks, Backlink Analytics _ Semrush.html",
      "sha256": "5b1b3c9e568bb08838ba43ff54324ef1963fed176c6a48f81d1454313a006e0e",
      "grade": "Observed table",
      "witness": "1,082",
      "job": "Inspect incoming links with attributes, first/last seen and source pages.",
      "data": "Extend edge records with anchor, rel, placement, validity and observation history; add provider crawling/indexing coverage.",
      "test": "A source URL linking twice with different anchors preserves both edges under documented identity rules.",
      "columns": [
        "Page AS",
        "Source page Title and URL",
        "Ext. Links",
        "Int. Links",
        "Anchor and Target URL",
        "First Seen",
        "Last Seen"
      ],
      "controls": [
        [
          "Send feedback",
          "access"
        ],
        [
          "Export to PDF",
          "export"
        ],
        [
          "Overview",
          "open-workspace"
        ],
        [
          "Backlinks",
          "open-workspace"
        ],
        [
          "Network Graph",
          "open-workspace"
        ],
        [
          "Anchors",
          "open-workspace"
        ],
        [
          "Indexed Pages",
          "open-workspace"
        ],
        [
          "Outbound Domains",
          "open-workspace"
        ],
        [
          "Bulk Analysis",
          "open-workspace"
        ],
        [
          "Export",
          "export"
        ],
        [
          "Filter by title or URL",
          "filter"
        ],
        [
          "Submit",
          "inspect-control"
        ],
        [
          "All",
          "filter"
        ],
        [
          "Active",
          "filter"
        ],
        [
          "New",
          "filter"
        ],
        [
          "Lost",
          "filter"
        ],
        [
          "Follow",
          "filter"
        ],
        [
          "Nofollow",
          "filter"
        ],
        [
          "Sponsored",
          "filter"
        ],
        [
          "UGC",
          "filter"
        ],
        [
          "Add filter",
          "filter"
        ],
        [
          "All items",
          "filter"
        ],
        [
          "descending",
          "filter"
        ],
        [
          "Row action (repeated)",
          "inspect-control"
        ],
        [
          "Reload page",
          "refresh"
        ]
      ],
      "navVariant": 3,
      "zones": [
        "Target, scope, active/new/lost",
        "All/Best presets, attributes and placement",
        "Paginated source–target edge table"
      ]
    },
    {
      "id": 33,
      "title": "Backlinks · best",
      "capture": "seo/off-page optimization/backlinks/backlinks/best/samatoos.ir_ Backlinks, Backlink Analytics _ Semrush.html",
      "sha256": "0ddb468db615f64aadb26b22ef002c2ae181e7efe0890ac037aed768e6b51fb2",
      "grade": "Observed filtered table",
      "witness": "Links per ref. domain: 1",
      "job": "Filter backlinks to a short list under a visible preset.",
      "data": "Requires richer edge metadata, stable sorting and deterministic per-domain selection.",
      "test": "Set one link per referring domain and verify the per-domain cap under ties; save the preset filters with the export.",
      "columns": [
        "Page AS",
        "Source page Title and URL",
        "Ext. Links",
        "Int. Links",
        "Anchor and Target URL",
        "First Seen",
        "Last Seen"
      ],
      "controls": [
        [
          "Send feedback",
          "access"
        ],
        [
          "Export to PDF",
          "export"
        ],
        [
          "Overview",
          "open-workspace"
        ],
        [
          "Backlinks",
          "open-workspace"
        ],
        [
          "Network Graph",
          "open-workspace"
        ],
        [
          "Anchors",
          "open-workspace"
        ],
        [
          "Indexed Pages",
          "open-workspace"
        ],
        [
          "Outbound Domains",
          "open-workspace"
        ],
        [
          "Bulk Analysis",
          "open-workspace"
        ],
        [
          "Export",
          "export"
        ],
        [
          "Filter by title or URL",
          "filter"
        ],
        [
          "Submit",
          "inspect-control"
        ],
        [
          "All",
          "filter"
        ],
        [
          "Active",
          "filter"
        ],
        [
          "New",
          "filter"
        ],
        [
          "Lost",
          "filter"
        ],
        [
          "Follow",
          "filter"
        ],
        [
          "Nofollow",
          "filter"
        ],
        [
          "Sponsored",
          "filter"
        ],
        [
          "UGC",
          "filter"
        ],
        [
          "Advanced filters",
          "filter"
        ],
        [
          "Clear",
          "filter"
        ],
        [
          "Link placement",
          "filter"
        ],
        [
          "Links per ref. domain",
          "filter"
        ],
        [
          "Mobile optimization",
          "filter"
        ],
        [
          "Add filter",
          "filter"
        ],
        [
          "Clear filters",
          "filter"
        ],
        [
          "All items",
          "filter"
        ],
        [
          "descending",
          "filter"
        ],
        [
          "Row action (repeated)",
          "inspect-control"
        ],
        [
          "Reload page",
          "refresh"
        ]
      ],
      "navVariant": 3,
      "zones": [
        "Target and Best subset count",
        "Active follow text links, content placement, mobile-friendly, one per domain",
        "Filtered edge table and selection-rule evidence"
      ]
    },
    {
      "id": 34,
      "title": "Backlink Bulk Analysis",
      "capture": "seo/off-page optimization/backlinks/bulk analysis/samatoos.ir_ Bulk Analysis, Backlink Analytics _ Semrush.html",
      "sha256": "a234efc6c0beb69443d622ed6f441d6e2322af67352d032cb1cd43687ae2c073",
      "grade": "Observed multi-target table",
      "witness": "Analyzed Targets ( 5 )",
      "job": "Compare target-level backlink metrics side by side.",
      "data": "Add batch provider access, per-target scoping, dated cached results and partial-failure states.",
      "test": "Five target rows persist when a provider fails on one. Each carries its scope, observation time and failure status.",
      "columns": [
        "Target",
        "Authority Score",
        "Backlinks",
        "Domains",
        "Monthly Visits",
        "Follow / Nofollow",
        "Text",
        "Image",
        "Form",
        "Frame",
        "Info"
      ],
      "controls": [
        [
          "Send feedback",
          "access"
        ],
        [
          "Export to PDF",
          "export"
        ],
        [
          "Overview",
          "open-workspace"
        ],
        [
          "Backlinks",
          "open-workspace"
        ],
        [
          "Network Graph",
          "open-workspace"
        ],
        [
          "Anchors",
          "open-workspace"
        ],
        [
          "Indexed Pages",
          "open-workspace"
        ],
        [
          "Outbound Domains",
          "open-workspace"
        ],
        [
          "Bulk Analysis",
          "open-workspace"
        ],
        [
          "Select results scope",
          "filter"
        ],
        [
          "Compare",
          "change-scope"
        ],
        [
          "Clear input",
          "filter"
        ],
        [
          "Export",
          "export"
        ],
        [
          "Row action (repeated)",
          "inspect-control"
        ],
        [
          "Reload page",
          "refresh"
        ]
      ],
      "navVariant": 3,
      "zones": [
        "Multiple targets and scopes",
        "Bulk analysis action",
        "One summary row per target"
      ]
    },
    {
      "id": 35,
      "title": "Backlink Network Graph",
      "capture": "seo/off-page optimization/backlinks/network graph/samatoos.ir_ Network Graph, Backlink Analytics _ Semrush.html",
      "sha256": "0f125603e1e9df9cee2faba12a09ac2ed135078f2c9042afb395254a6e327abf",
      "grade": "Partial summary with drill-down gate",
      "witness": "Healthy",
      "job": "Assess connectivity and topical composition of a link neighborhood.",
      "data": "Needs multi-hop link graph, category labels, sampling policy and edge timestamps. The capture offers limited node detail.",
      "test": "Every displayed neighbor and edge traces to a dated observation; expose cutoffs for depth and node count.",
      "columns": [
        "Category",
        "Referring Domains"
      ],
      "controls": [
        [
          "Send feedback",
          "access"
        ],
        [
          "Export to PDF",
          "export"
        ],
        [
          "Overview",
          "open-workspace"
        ],
        [
          "Backlinks",
          "open-workspace"
        ],
        [
          "Network Graph",
          "open-workspace"
        ],
        [
          "Anchors",
          "open-workspace"
        ],
        [
          "Indexed Pages",
          "open-workspace"
        ],
        [
          "Outbound Domains",
          "open-workspace"
        ],
        [
          "Bulk Analysis",
          "open-workspace"
        ],
        [
          "Export",
          "export"
        ],
        [
          "Select category",
          "filter"
        ],
        [
          "Upgrade to Pro",
          "access"
        ],
        [
          "Reload page",
          "refresh"
        ]
      ],
      "navVariant": 3,
      "zones": [
        "Target and network status",
        "Referring network up to three tiers",
        "Node detail and incoming domains; drill-down gated in capture"
      ]
    },
    {
      "id": 36,
      "title": "Outbound Domains",
      "capture": "seo/off-page optimization/backlinks/outbound domains/samatoos.ir_ Outbound Domains, Backlink Analytics _ Semrush.html",
      "sha256": "1ea0dfb48a07308210676cdb5386668bafe11f8430ea85217692a8459e2f42ff",
      "grade": "Observed table",
      "witness": "Outbound Domains 1 - 100",
      "job": "Find domains linked from the target and monitor changes.",
      "data": "A scoped owned crawl can supply observed outlinks. Add external-edge aggregation, comparable rechecks and an index for arbitrary targets.",
      "test": "One target hostname reached from two pages increases link count twice and unique domains once. Missing recrawls remain unverified.",
      "columns": [
        "AS",
        "Root Domain / Category",
        "Outbound Links",
        "First Seen",
        "Last Seen"
      ],
      "controls": [
        [
          "Send feedback",
          "access"
        ],
        [
          "Export to PDF",
          "export"
        ],
        [
          "Overview",
          "open-workspace"
        ],
        [
          "Backlinks",
          "open-workspace"
        ],
        [
          "Network Graph",
          "open-workspace"
        ],
        [
          "Anchors",
          "open-workspace"
        ],
        [
          "Indexed Pages",
          "open-workspace"
        ],
        [
          "Outbound Domains",
          "open-workspace"
        ],
        [
          "Bulk Analysis",
          "open-workspace"
        ],
        [
          "Export",
          "export"
        ],
        [
          "Category",
          "filter"
        ],
        [
          "Authority Score",
          "inspect-control"
        ],
        [
          "descending",
          "filter"
        ],
        [
          "Row action (repeated)",
          "inspect-control"
        ],
        [
          "Reload page",
          "refresh"
        ]
      ],
      "navVariant": 3,
      "zones": [
        "Source domain and index date",
        "Category and scope filters",
        "Outbound domains and supporting outgoing edges"
      ]
    },
    {
      "id": 37,
      "title": "Backlink Analytics · overview",
      "capture": "seo/off-page optimization/backlinks/overview/samatoos.ir_ Overview, Backlink Analytics _ Semrush.html",
      "sha256": "3ceef07d11f18d288a8b7557e3457a7161f084b84591d620fdbdc2cfdf46dc50",
      "grade": "Observed summary",
      "witness": "Referring IPs",
      "job": "Compare profiles by domains, addresses, link type, attributes and time.",
      "data": "Add graph snapshots, DNS/IP observation time, stable grouping and explicitly provided scores.",
      "test": "Map text/image/form/frame counts to the same edge set or label exclusions. Keep dated domain counts separate from other reports.",
      "columns": [
        "Domain/URL",
        "Authority Score",
        "Referring Domains",
        "Backlinks",
        "Referring IPs",
        "Monthly Visits",
        "Organic Traffic",
        "Categories",
        "samatoos.ir samatoos.ir",
        "faragostar.net faragostar.net",
        "ican.ir ican.ir",
        "chargoon.com chargoon.com",
        "systemgroup.net systemgroup.net",
        "Authority Score Range",
        "Referring Domain",
        "AS"
      ],
      "controls": [
        [
          "Send feedback",
          "access"
        ],
        [
          "Export to PDF",
          "export"
        ],
        [
          "Overview",
          "open-workspace"
        ],
        [
          "Backlinks",
          "open-workspace"
        ],
        [
          "Network Graph",
          "open-workspace"
        ],
        [
          "Anchors",
          "open-workspace"
        ],
        [
          "Indexed Pages",
          "open-workspace"
        ],
        [
          "Outbound Domains",
          "open-workspace"
        ],
        [
          "Bulk Analysis",
          "open-workspace"
        ],
        [
          "Select option",
          "inspect-control"
        ],
        [
          "Add competitor",
          "change-scope"
        ],
        [
          "Compare",
          "change-scope"
        ],
        [
          "Cancel",
          "local-ui"
        ],
        [
          "Row action (repeated)",
          "inspect-control"
        ],
        [
          "Suggest widget",
          "inspect-control"
        ],
        [
          "Reload page",
          "refresh"
        ]
      ],
      "navVariant": 3,
      "zones": [
        "Compared targets and scope",
        "Authority, referring domains and link trends",
        "Attributes, types and top categories"
      ]
    },
    {
      "id": 38,
      "title": "Referring Domains",
      "capture": "seo/off-page optimization/referring domains/samatoos.ir, Referring Domains _ Semrush.html",
      "sha256": "c92f6920f70879a83718c37f10bda0d4b7d8ec83f290d838eccc5a90cc02f81d",
      "grade": "Observed table",
      "witness": "444",
      "job": "Group incoming links by source domain, status and date.",
      "data": "Build registrable-domain grouping alongside hostname grouping with a versioned public suffix list and subdomain mode.",
      "test": "Two source hosts under one registrable domain count twice in host mode and once in domain mode.",
      "columns": [
        "AS",
        "Root Domain / Category",
        "Backlinks",
        "Country / IP",
        "First Seen",
        "Last Seen"
      ],
      "controls": [
        [
          "Send feedback",
          "access"
        ],
        [
          "Export to PDF",
          "export"
        ],
        [
          "Export",
          "export"
        ],
        [
          "Filter by referring domain",
          "filter"
        ],
        [
          "Submit",
          "inspect-control"
        ],
        [
          "All",
          "filter"
        ],
        [
          "Active",
          "filter"
        ],
        [
          "New",
          "filter"
        ],
        [
          "Lost",
          "filter"
        ],
        [
          "Follow",
          "filter"
        ],
        [
          "Nofollow",
          "filter"
        ],
        [
          "Add filter",
          "filter"
        ],
        [
          "descending",
          "filter"
        ],
        [
          "Row action (repeated)",
          "inspect-control"
        ],
        [
          "Reload page",
          "refresh"
        ]
      ],
      "navVariant": 3,
      "zones": [
        "Target and time scope",
        "New/lost and active/follow filters",
        "Referring-domain rows to source links"
      ]
    },
    {
      "id": 39,
      "title": "AI Sources Overview",
      "capture": "seo/off-page optimization/sources overview/Sources Overview_ See who AI platforms cite when recommending brands in your industry.html",
      "sha256": "ff72417de81e243efe9a209a84b571755eee047428913d00a88c2d1c608479c1",
      "grade": "Landing with competitor inputs",
      "witness": "Get insights",
      "job": "Discover which pages and domains AI answers cite for an industry and competitors.",
      "data": "Requires sampled prompts, answer snapshots, platform, language, timestamp and citation extraction. Four entered peers do not prove a completed run.",
      "test": "Keep an uncited brand mention distinct from a citation. Save answer evidence, prompts and run denominator before computing share.",
      "columns": [],
      "controls": [
        [
          "Enter domain",
          "change-scope"
        ],
        [
          "Clear",
          "filter"
        ],
        [
          "Get insights",
          "refresh"
        ],
        [
          "Delete",
          "inspect-control"
        ],
        [
          "warbyparker.com View free example",
          "inspect-control"
        ],
        [
          "What is a Sources Overview?",
          "access"
        ],
        [
          "How can I use this information to get more AI mentions?",
          "access"
        ],
        [
          "How do I compete for pages I can't get added to?",
          "access"
        ],
        [
          "How is the data in the Sources Overview calculated?",
          "access"
        ],
        [
          "How do I focus the report on what matters to me?",
          "access"
        ]
      ],
      "navVariant": 1,
      "zones": [
        "Brand and competitor inputs",
        "Industry source setup",
        "Cited domains/URLs and prompt detail from manual"
      ]
    },
    {
      "id": 40,
      "title": "SEO Dashboard",
      "capture": "seo/seo dashboard/SEO Dashboard_ samatoos.ir.html",
      "sha256": "b97ff18973e2bb7c7a026c2ae8bd434efc1716133221900049dd2fe8930868dc",
      "grade": "Observed summary with fallback",
      "witness": "This dashboard shows Worldwide data instead",
      "job": "Monitor a project across organic, backlink, AI and project-specific tools.",
      "data": "Aggregate asynchronous providers with a per-card scope/freshness contract. Preserve requested and effective geography independently.",
      "test": "Selecting Iran must preserve the visible worldwide fallback for applicable cards while tracking cards retain their campaign settings.",
      "columns": [
        "Keywords",
        "Position",
        "Visibility",
        "Top Pages to Optimize"
      ],
      "controls": [
        [
          "Send feedback",
          "access"
        ],
        [
          "Project: samatoos.ir",
          "change-scope"
        ],
        [
          "Create project",
          "project"
        ],
        [
          "Share",
          "inspect-control"
        ],
        [
          "Settings",
          "preferences"
        ],
        [
          "Worldwide",
          "change-scope"
        ],
        [
          "US",
          "change-scope"
        ],
        [
          "UK",
          "change-scope"
        ],
        [
          "Select option",
          "inspect-control"
        ],
        [
          "Close notification",
          "local-ui"
        ],
        [
          "Semrush Data",
          "change-scope"
        ],
        [
          "Google Analytics",
          "change-scope"
        ],
        [
          "Google Search Console",
          "change-scope"
        ],
        [
          "Set up",
          "preferences"
        ],
        [
          "Get free trial",
          "access"
        ],
        [
          "Close",
          "local-ui"
        ],
        [
          "Competitors settings",
          "preferences"
        ],
        [
          "yar.cloud SEO leader 8.1K",
          "inspect-control"
        ],
        [
          "systemgroup.net AI leader 2.4K",
          "inspect-control"
        ],
        [
          "chargoon.com 1.4K",
          "inspect-control"
        ],
        [
          "faragostar.net 479",
          "inspect-control"
        ],
        [
          "barsasoft.com 108",
          "inspect-control"
        ],
        [
          "سماتوس You 96",
          "inspect-control"
        ],
        [
          "hesabrayan.com 74",
          "inspect-control"
        ],
        [
          "ICAN 39",
          "inspect-control"
        ],
        [
          "سامان‌بان Most relevant 10",
          "inspect-control"
        ],
        [
          "گروه مهندسی آی‌کن n/a",
          "inspect-control"
        ],
        [
          "سایدا 0",
          "inspect-control"
        ]
      ],
      "navVariant": 2,
      "zones": [
        "Project selector and effective-market notice",
        "Traffic, keywords, authority, links and AI cards",
        "Site audit, tracking and owned-source panels"
      ]
    },
    {
      "id": 41,
      "title": "Position Tracking Landscape",
      "capture": "seo/site performance/position tracking/samatoos.ir_ Landscape, Position Tracking.html",
      "sha256": "4ef535192f614929e94a4c7ed53738557f97f86be6d59b216f614e3f10823242",
      "grade": "Observed campaign",
      "witness": "Keywords: 10",
      "job": "Measure a fixed list daily by location, device, engine and competitor.",
      "data": "DS derives rank history from comparable imports. Add a scheduler, credits, collection depth, baselines and documented visibility weighting.",
      "test": "The ten-keyword English US desktop campaign stays distinct from the Persian query language. A missed poll cannot become a rank loss.",
      "columns": [
        "Keyword",
        "Pos.",
        "Visibility",
        "Visibility gain",
        "Visibility loss",
        "URL",
        "Keywords",
        "Avg. position",
        "Est. traffic"
      ],
      "controls": [
        [
          "Send feedback",
          "access"
        ],
        [
          "Project: samatoos.ir",
          "change-scope"
        ],
        [
          "Export to Looker Studio",
          "export"
        ],
        [
          "Export to PDF",
          "export"
        ],
        [
          "Share",
          "inspect-control"
        ],
        [
          "Set up alerts",
          "preferences"
        ],
        [
          "Open settings",
          "preferences"
        ],
        [
          "Campaign target: desktop google United States English",
          "change-scope"
        ],
        [
          "None",
          "inspect-control"
        ],
        [
          "Share of Voice Share of Voice",
          "inspect-control"
        ],
        [
          "Landscape",
          "open-workspace"
        ],
        [
          "Overview",
          "open-workspace"
        ],
        [
          "Rankings Distribution",
          "open-workspace"
        ],
        [
          "Tags",
          "filter"
        ],
        [
          "Pages",
          "open-workspace"
        ],
        [
          "Cannibalization",
          "open-workspace"
        ],
        [
          "Competitors Discovery",
          "open-workspace"
        ],
        [
          "Devices & Locations",
          "change-scope"
        ],
        [
          "Add domain",
          "change-scope"
        ],
        [
          "Clear",
          "filter"
        ],
        [
          "Select date period",
          "change-scope"
        ],
        [
          "More information",
          "access"
        ],
        [
          "Copy all",
          "copy"
        ],
        [
          "Close notification",
          "local-ui"
        ],
        [
          "Get free trial",
          "access"
        ],
        [
          "Tag keywords",
          "saved-list"
        ],
        [
          "Add competitors",
          "change-scope"
        ],
        [
          "Top",
          "inspect-control"
        ],
        [
          "Improved",
          "filter"
        ],
        [
          "Declined",
          "filter"
        ],
        [
          "descending",
          "filter"
        ],
        [
          "Desktop",
          "change-scope"
        ],
        [
          "Mobile",
          "change-scope"
        ],
        [
          "Tablet",
          "change-scope"
        ]
      ],
      "navVariant": 1,
      "zones": [
        "Project, Google target, device, language and period",
        "Visibility, estimated traffic and mean position",
        "Rank distribution, tracked keywords and competitors"
      ]
    },
    {
      "id": 42,
      "title": "Site Audit project list",
      "capture": "seo/site performance/site audit/SEO Audit Tool_ Run a Free Audit of Your Website.html",
      "sha256": "aebe86e0dfa9029be7e298306bb49c2a59b3478528b6331660ad28a26fc46661",
      "grade": "Project list with unavailable data",
      "witness": "Data is unavailable",
      "job": "Start a project crawl and review site health and issue categories.",
      "data": "DS already supports crawling, evidence, replay, exports and review. Align coverage, denominators and rule definitions for cross-tool comparisons.",
      "test": "A project with unavailable audit data shows pending/unavailable; an empty or capped crawl cannot produce a clean health score.",
      "columns": [
        "Project",
        "Last Update",
        "Pages Crawled",
        "Site Health",
        "AI Search Health",
        "Errors",
        "Warnings",
        "Crawlability",
        "HTTPS",
        "Int. SEO",
        "Site Performance",
        "Internal Linking",
        "Markups",
        "Core Web Vitals"
      ],
      "controls": [
        [
          "Project name or domain",
          "project"
        ],
        [
          "Create project",
          "project"
        ],
        [
          "ascending",
          "filter"
        ],
        [
          "Row action (repeated)",
          "inspect-control"
        ]
      ],
      "navVariant": 1,
      "zones": [
        "Project chooser and create action",
        "Last audit, pages and health columns",
        "Project row with unavailable data; DS run explorer proposed"
      ]
    },
    {
      "id": 43,
      "title": "Projects",
      "capture": "seo/projects/Semrush Projects_ Take control of your data.html",
      "sha256": "ba916ff42477471dacbd0cbe1404b37a0e39be6dd667592b19e90a55016560c4",
      "grade": "Observed portfolio with mixed source states",
      "witness": "Create Project, Connect GSC and Site Health Reload visible together",
      "job": "Choose a site, check data freshness and open its Dashboard.",
      "data": "Project identity and domain, independent dated metrics, connection and refresh states.",
      "test": "Create a second project and switch between sites. A missing connection or failed health check must not erase other metrics or appear as zero. Keep estimates separate from GSC clicks.",
      "columns": [],
      "controls": [
        [
          "Create Project",
          "project"
        ],
        [
          "Share",
          "inspect-control"
        ],
        [
          "Connect GSC",
          "access"
        ],
        [
          "Reload",
          "refresh"
        ],
        [
          "Close notification",
          "local-ui"
        ],
        [
          "Close recommendation card",
          "local-ui"
        ],
        [
          "Scroll right",
          "local-ui"
        ]
      ],
      "navVariant": 1,
      "zones": [
        "Recommendation strip above Projects, Share and Create Project",
        "Google connection prompt with Organic Traffic and Clicks (GSC)",
        "Project cards with domain, AI visibility, mentions, Site Health, visibility, organic traffic, organic keywords, backlinks, changes and freshness"
      ]
    }
  ],
  "navVariants": [
    [
      [
        "Projects",
        [
          "Projects",
          "Dashboard"
        ]
      ],
      [
        "Site Performance",
        [
          "Site Audit",
          "Position Tracking"
        ]
      ],
      [
        "Competitive Analysis",
        [
          "Domain Overview",
          "Organic Rankings",
          "Organic Rankings 2.0",
          "Top Pages",
          "Compare Domains",
          "Keyword Gap",
          "Backlink Gap"
        ]
      ],
      [
        "Keyword Research",
        [
          "Keyword Overview",
          "Keyword Magic Tool",
          "Keyword Magic Tool 2.0",
          "Keyword Strategy Builder",
          "Saved Keywords"
        ]
      ],
      [
        "Content Ideas",
        [
          "SEO Writing Assistant",
          "Topic Research",
          "SEO Content Template"
        ]
      ],
      [
        "Off-Page Optimization",
        [
          "Sources Overview",
          "Backlinks",
          "Referring Domains",
          "Backlink Audit"
        ]
      ],
      [
        "Extras",
        [
          "Sensor",
          "SEOquake",
          "Semrush Rank"
        ]
      ],
      [
        "Other",
        [
          "On Page SEO Checker",
          "Organic Traffic Insights",
          "Link Building"
        ]
      ]
    ],
    [
      [
        "Projects",
        [
          "Projects",
          "Dashboard"
        ]
      ],
      [
        "Site Performance",
        [
          "Site Audit",
          "Position Tracking"
        ]
      ],
      [
        "Competitive Analysis",
        [
          "Domain Overview",
          "Organic Rankings",
          "Organic Rankings 2.0",
          "Top Pages",
          "Compare Domains",
          "Keyword Gap",
          "Backlink Gap"
        ]
      ],
      [
        "Keyword Research",
        [
          "Keyword Overview",
          "Keyword Magic Tool",
          "Keyword Magic Tool 2.0",
          "Keyword Strategy Builder",
          "Saved Keywords"
        ]
      ],
      [
        "Content Ideas",
        [
          "SEO Writing Assistant",
          "Topic Research",
          "SEO Content Template"
        ]
      ],
      [
        "Link Building",
        [
          "Backlinks",
          "Referring Domains",
          "Backlink Audit"
        ]
      ],
      [
        "Extras",
        [
          "Sensor",
          "SEOquake",
          "Semrush Rank"
        ]
      ],
      [
        "Other",
        [
          "On Page SEO Checker",
          "Organic Traffic Insights",
          "Link Building"
        ]
      ]
    ],
    [
      [
        "Projects",
        [
          "Projects",
          "Dashboard"
        ]
      ],
      [
        "Site Performance",
        [
          "Site Audit",
          "Position Tracking"
        ]
      ],
      [
        "Competitive Analysis",
        [
          "Domain Overview",
          "Organic Rankings",
          "Organic Rankings 2.0",
          "Top Pages",
          "Compare Domains",
          "Keyword Gap",
          "Backlink Gap"
        ]
      ],
      [
        "Keyword Research",
        [
          "Keyword Overview",
          "Keyword Magic Tool",
          "Keyword Magic Tool 2.0",
          "Keyword Strategy Builder",
          "Saved Keywords"
        ]
      ],
      [
        "Content Ideas",
        [
          "SEO Writing Assistant"
        ]
      ],
      [
        "Off-Page Optimization",
        [
          "Sources Overview",
          "Backlinks",
          "Referring Domains",
          "Backlink Audit"
        ]
      ],
      [
        "Extras",
        [
          "Sensor",
          "SEOquake",
          "Semrush Rank"
        ]
      ],
      [
        "Other",
        [
          "On Page SEO Checker",
          "Organic Traffic Insights"
        ]
      ]
    ]
  ],
  "metrics": [
    {
      "metric": "Crawl finding",
      "grain": "run × rule version × affected URL/evidence",
      "source": "Owned crawl and saved observations",
      "method": "Count unique finding IDs and distinct affected URLs separately. Show attempted, fetched, eligible and unassessed counts.",
      "acceptance": "A missing destination in a capped crawl stays unassessed. A repeat issue on one URL cannot inflate affected pages.",
      "availability": "DS available"
    },
    {
      "metric": "Owned search CTR",
      "grain": "property × interval × dimension set × search type",
      "source": "Search Console export or authorized API",
      "method": "Sum clicks divided by sum impressions at a compatible grain. Persist property and aggregation type.",
      "acceptance": "Zero impressions yields null. Query detail can omit rows present in property totals.",
      "availability": "DS import and API wiring"
    },
    {
      "metric": "Average search position",
      "grain": "property × query/page/country/device × date × search type",
      "source": "GSC impressions",
      "method": "Use the provider’s average position at the stored grain. Where aggregation is valid, weight by impressions.",
      "acceptance": "A GSC average of 7.4 cannot enter a discrete SERP ranking series.",
      "availability": "DS supports source kinds; enforce in all reports"
    },
    {
      "metric": "Organic SERP rank",
      "grain": "provider × engine × location × language × device × observed time × raw query × result type × rank",
      "source": "Scoped SERP capture",
      "method": "Keep every ranked result and SERP feature slot. Derive best organic rank per exact host or registrable domain under an explicit scope.",
      "acceptance": "Keep ranks 7 and 10 for the repeated URL in the reference capture. Best domain rank equals 7.",
      "availability": "DS best-rank logic verified on real saved input"
    },
    {
      "metric": "Tracked visibility",
      "grain": "campaign × fixed keyword cohort × market × capture",
      "source": "Completed scheduled SERPs plus versioned CTR weights",
      "method": "Suggested project metric: average of w(rank)/w(1) across comparable completed keyword checks. Show completed/expected and depth. Weight by volume only for a separately named share measure.",
      "acceptance": "All observed rank-one terms give 100%. A failed fetch remains missing. Exclude cohort changes from like-for-like trend.",
      "availability": "Build collection and version the metric"
    },
    {
      "metric": "Keyword search volume",
      "grain": "provider × market × raw term or provider group × month or averaging window",
      "source": "Keyword data provider, licensed export",
      "method": "Store units, match/close-variant semantics, period and provider refresh time. Keep global, regional and local values distinct.",
      "acceptance": "US 50 and global 470 survive separate projections. Unsupported IR returns a reason and null.",
      "availability": "Import some fields; market-specific feed needed"
    },
    {
      "metric": "Estimated organic traffic",
      "grain": "provider/model × target scope × market × date × device",
      "source": "Ranking corpus joined to volumes and CTR model",
      "method": "Model monthly clicks as sum of volume × calibrated CTR by keyword, applying an explicit multi-listing policy. Expose query and volume coverage, curve version and omitted terms.",
      "acceptance": "On held-out owned properties compare estimates with compatible GSC clicks; report signed bias and absolute error by volume band, including zero-coverage sites.",
      "availability": "New model or licensed vendor estimate"
    },
    {
      "metric": "Keyword difficulty",
      "grain": "provider × algorithm version × term × market × SERP date",
      "source": "Provider metric or top-ten organic pages plus referring-domain data",
      "method": "Namespace the score by vendor. Train any new opportunity model against a defined outcome and time horizon.",
      "acceptance": "Two vendor scores coexist. A missing backlink observation cannot become KD 0.",
      "availability": "External for vendor score"
    },
    {
      "metric": "Organic keyword gap",
      "grain": "capture × scoped domain set × query × depth",
      "source": "Shared search corpus for all compared targets",
      "method": "Within the same measured cohort, use set intersection and differences. Persist observed depth and identities.",
      "acceptance": "Joining desktop and mobile must not create a shared keyword. Missing in sample stays scoped.",
      "availability": "DS sample-level comparison exists"
    },
    {
      "metric": "SERP overlap and briefs",
      "grain": "capture context × query pair; brief × cited page/row",
      "source": "SERP results plus optional page text",
      "method": "Jaccard of canonical result URL sets. DS clusters require at least two shared URLs and at least half the union. Add editorial review for intent and Persian spelling variants.",
      "acceptance": "Queries sharing 2 of 4 distinct URLs meet the numeric threshold. Distinct markets never pair.",
      "availability": "DS local clusters/briefs"
    },
    {
      "metric": "Referring domains and links",
      "grain": "index × target scope × observation window × edge",
      "source": "Licensed backlink index, imports or narrowly scoped crawl",
      "method": "Retain source URL, target URL, rel, anchor, first/last seen and crawl time. Present unique hosts and registrable domains as different groupings.",
      "acceptance": "Two source pages on one host can yield two links and one host. A missing recheck alone cannot label a link lost.",
      "availability": "DS groups imported source hosts; index needed"
    },
    {
      "metric": "Authority metrics",
      "grain": "provider and version × named scope × observation time",
      "source": "Vendor index and model",
      "method": "Preserve Ahrefs DR, Semrush AS and any local model as separately named values with provenance.",
      "acceptance": "Semrush AS 9 and Ahrefs DR 7 can coexist for samatoos.ir.",
      "availability": "Vendor enrichment"
    },
    {
      "metric": "AI citations and mentions",
      "grain": "prompt version × model/surface × locale × time × repeat",
      "source": "Observed answer and its cited URLs",
      "method": "Calculate mention rate over successful answers, and citation rate from explicitly linked sources. Retain failed responses and sample size.",
      "acceptance": "An uncited brand mention increments mentions only. Local page rubrics cannot enter the observations table.",
      "availability": "New measured dataset"
    },
    {
      "metric": "Traffic analytics / market share",
      "grain": "panel provider × scope × channel × country × month × device",
      "source": "Clickstream/panel model for competitors; owner analytics for own sites",
      "method": "Keep modeled all-channel visits and estimated search clicks separate. Market share requires a declared competitor universe.",
      "acceptance": "An organic-click estimate cannot populate total visits; unknown channels stay unavailable.",
      "availability": "License, defer or show owned analytics only"
    }
  ],
  "baseline": "affd6f1689558bda58919bf13a9eb338fc3060be",
  "actions": [
    {
      "id": "open-workspace",
      "label": "Open a report",
      "trigger": "User selects a report or its local tab",
      "inputs": "project or ad hoc scope; destination; source view",
      "owner": "Report router (proposed); DS project/run lookup",
      "output": "Hydrate the selected view and set the active tab. Restore the previous query and scroll on Back.",
      "check": "An unavailable source opens the destination with its setup/coverage state."
    },
    {
      "id": "change-scope",
      "label": "Change target, market or period",
      "trigger": "Apply target, search engine, device, location or time window",
      "inputs": "target kind and ID; requested market; effective market; capture window",
      "owner": "Scope-aware report reader (proposed)",
      "output": "Recompute affected panels, update the URL, reset pagination and retain compatible filters.",
      "check": "An unsupported country stays visible with the fallback market or an unavailable result."
    },
    {
      "id": "filter",
      "label": "Filter, group or sort",
      "trigger": "Apply a preset, filter, group or column sort",
      "inputs": "dataset, filters, sort direction, scope, view",
      "owner": "Typed report query (proposed)",
      "output": "Show matching rows and totals, persist query state and return to page one.",
      "check": "Changing display order preserves distinct row identities and metric values."
    },
    {
      "id": "paginate",
      "label": "Page through results",
      "trigger": "Move to another page or depth range",
      "inputs": "query identity; stable ordering; cursor or requested rank depth",
      "owner": "Paged report reader (proposed)",
      "output": "Preserve filters and ties. Returning from a detail view restores the previous page.",
      "check": "Exhausted rows and missing depth are separate outcomes."
    },
    {
      "id": "select",
      "label": "Select rows",
      "trigger": "Select rows or all matching records",
      "inputs": "stable row IDs; selection scope; query fingerprint",
      "owner": "Report selection state (proposed)",
      "output": "Display selected count and enable compatible actions.",
      "check": "Changing filters cannot silently turn a page selection into all results."
    },
    {
      "id": "columns",
      "label": "Choose columns",
      "trigger": "Toggle visible columns or units",
      "inputs": "report schema; stored layout preferences; compatible units",
      "owner": "Report presentation preferences (proposed)",
      "output": "Persist the layout for this view; keep calculation units in metadata.",
      "check": "A missing metric retains its availability state."
    },
    {
      "id": "export",
      "label": "Export the view",
      "trigger": "Download table, report or selected records",
      "inputs": "format, query fingerprint, chosen rows, columns and market",
      "owner": "DS reporting.export / reporting.workbook; extend for report tables",
      "output": "Return an artifact and keep the current view state.",
      "check": "CSV and UI must reconcile on the same filtered grain."
    },
    {
      "id": "detail",
      "label": "Inspect a row or KPI",
      "trigger": "Open a row, linked count, chart point or page",
      "inputs": "source report, row or metric ID, date, filter and return cursor",
      "owner": "Evidence reader or filtered report reader (proposed); reuse DS evidence IDs",
      "output": "Open its scoped child report, page evidence or date slice.",
      "check": "Back restores the originating scope and filter."
    },
    {
      "id": "saved-list",
      "label": "Save selected keywords",
      "trigger": "Save from Overview, Magic or Gap",
      "inputs": "raw keyword IDs, market, project/list ID and optional tags",
      "owner": "Keyword list writer (proposed)",
      "output": "Return saved and already-present counts; leave the original selection recoverable.",
      "check": "An exact duplicate returns feedback; different market contexts stay attributable."
    },
    {
      "id": "campaign",
      "label": "Send list to tracking",
      "trigger": "Choose selected terms and a campaign",
      "inputs": "keyword memberships; project; engine; target, market and device",
      "owner": "Campaign membership writer (proposed)",
      "output": "Open the target campaign, preserving its source list ID.",
      "check": "A second submission cannot create duplicate expected checks."
    },
    {
      "id": "serp",
      "label": "Inspect a dated SERP",
      "trigger": "Open keyword, campaign date and observed best rank",
      "inputs": "campaign/keyword, market, device, capture ID and depth",
      "owner": "Dated SERP reader (proposed); reuse research.intelligence ranks",
      "output": "Open raw result slots including repeated URLs and separate feature rows.",
      "check": "Missing capture stays missing. Back returns to the same campaign/date."
    },
    {
      "id": "gap",
      "label": "Compare targets",
      "trigger": "Choose target scopes and submit a gap comparison",
      "inputs": "owned target; competitors; common corpus, period and depth",
      "owner": "research.intelligence.competitor_gaps; extend with scope-aware query reader",
      "output": "Return exclusive/intersecting query sets and the observations per target.",
      "check": "A missing corpus on a rival cannot establish an exclusive query."
    },
    {
      "id": "competing-page",
      "label": "Inspect a competitor page",
      "trigger": "Open the rival’s ranking URL for a gap keyword",
      "inputs": "competitor, raw query, date/market, result URL, originating gap row",
      "owner": "Page/position evidence reader (proposed); reuse indexed URL observations",
      "output": "Show the dated URL/rank and matching page snapshot if available.",
      "check": "No saved snapshot leaves the observed URL/rank usable."
    },
    {
      "id": "audit-open",
      "label": "Open a completed audit",
      "trigger": "Choose a project and run",
      "inputs": "project ID, run ID, crawl scope and completion",
      "owner": "History.list_runs and ui.audit_read (existing)",
      "output": "Open Overview with eligible and unassessed page counts.",
      "check": "An empty project offers setup and does not show zero errors."
    },
    {
      "id": "affected-url",
      "label": "Inspect an affected URL",
      "trigger": "Click an affected-page count or a URL",
      "inputs": "run, rule, URL and evidence ID",
      "owner": "ui.audit_read and observation artifacts (existing)",
      "output": "Open the inspected URL and its evidence; retain rule filter and run.",
      "check": "An unobserved link target remains unassessed."
    },
    {
      "id": "finding",
      "label": "Review a finding",
      "trigger": "Open finding details and record a disposition",
      "inputs": "project, run, rule, URL/evidence IDs and decision",
      "owner": "History.save_finding_review (existing)",
      "output": "Save decision; return to the filtered finding or project queue.",
      "check": "Two evidence IDs in one finding count as one finding."
    },
    {
      "id": "rerun",
      "label": "Rerun and compare",
      "trigger": "Run the saved target and compare it with the earlier run",
      "inputs": "project/target; crawl settings; old run; new compatible run",
      "owner": "seo.audit and seo.compare (existing)",
      "output": "Open comparable new/persistent/resolved findings and coverage changes.",
      "check": "A previously observed page outside the new crawl cannot be called fixed."
    },
    {
      "id": "editor",
      "label": "Edit a plan or draft",
      "trigger": "Assign a cluster, edit text or accept a suggestion",
      "inputs": "project, draft/plan version, topic or source reference",
      "owner": "research.content_plan plus proposed revision writer",
      "output": "Persist a versioned edit and retain supporting evidence.",
      "check": "Regenerating a brief cannot overwrite a manually accepted assignment."
    },
    {
      "id": "link-review",
      "label": "Review a link or prospect",
      "trigger": "Inspect a source–target edge and assign a status",
      "inputs": "project; edge/prospect ID; rule and observation time",
      "owner": "Link evidence reader and review writer (proposed)",
      "output": "Open supporting edge and persist local disposition.",
      "check": "Repeated observation does not create a second decision."
    },
    {
      "id": "refresh",
      "label": "Refresh or run a report",
      "trigger": "Submit settings or request updated observations",
      "inputs": "project/target; source, market, run settings and prior capture",
      "owner": "DS ToolRunner; report-specific acquisition adapter (proposed)",
      "output": "Return job ID, last completed view, partial status and source metadata.",
      "check": "A failed refresh leaves the previous observation dated and intact."
    },
    {
      "id": "access",
      "label": "Inspect prerequisite",
      "trigger": "Open help, setup, gated control or external handoff",
      "inputs": "view ID; capability; source or permission state",
      "owner": "Availability and help presenter (proposed)",
      "output": "Identify the prerequisite, local import route, or external destination.",
      "check": "An unavailable vendor score stays unavailable."
    },
    {
      "id": "inspect-control",
      "label": "Inspect a captured control",
      "trigger": "Named control exists; precise effect requires a separate observation",
      "inputs": "screen, accessible name; viewport and open/closed state",
      "owner": "Reference capture required",
      "output": "Record the open state, resulting data change and Back behavior before binding a command.",
      "check": "Open evidence question; excluded from confirmed interaction passes."
    },
    {
      "id": "preferences",
      "label": "Open project or report settings",
      "trigger": "Open settings or a connection picker",
      "inputs": "project ID, report and capability",
      "owner": "Project preferences; reuse DS Google connection state",
      "output": "Show current settings, retain the return view, and save only after explicit confirmation.",
      "check": "Cancelling leaves the original state intact."
    },
    {
      "id": "local-ui",
      "label": "Toggle or dismiss a panel",
      "trigger": "Change a presentation state",
      "inputs": "panel ID and previous open state",
      "owner": "Local presentation state (proposed)",
      "output": "Update the selected panel and preserve the current dataset.",
      "check": "Opening or closing a panel cannot modify observations."
    },
    {
      "id": "copy",
      "label": "Copy selected values",
      "trigger": "Request the visible or selected rows",
      "inputs": "selection and active view",
      "owner": "Client clipboard formatter (proposed)",
      "output": "Copy explicitly selected terms or text, retaining source selection.",
      "check": "Empty selection cannot silently copy the entire dataset."
    },
    {
      "id": "import",
      "label": "Import observations",
      "trigger": "Select a compatible local file",
      "inputs": "file, project, schema, source and scope",
      "owner": "research.import; proposed file-type adapters",
      "output": "Normalize and validate rows, report skipped rows and return to the relevant view.",
      "check": "A repeat import retains source-row identity."
    },
    {
      "id": "project",
      "label": "Create or select a project",
      "trigger": "Open project creation or lookup",
      "inputs": "project name, owner target, optional integrations",
      "owner": "Existing DS project and target operations",
      "output": "Open the project with its own runs and configuration.",
      "check": "Changing projects isolates campaigns, lists and review state."
    },
    {
      "id": "transfer",
      "label": "Send keywords to another tool",
      "trigger": "Select keywords and a destination",
      "inputs": "raw term IDs, source list/context, destination, project and market",
      "owner": "Proposed workflow handoff; destination-specific writer",
      "output": "Preserve selected terms, their evidence and scope; report duplicate or unsupported entries.",
      "check": "Opening a destination chooser cannot start collection."
    }
  ],
  "journeys": [
    {
      "title": "Keyword → saved list → campaign → SERP",
      "steps": [
        [
          "family9",
          "saved-list",
          "family13",
          "Select اتوماسیون اداری in the captured US desktop context; store its raw identity and market in the project list."
        ],
        [
          "family13",
          "campaign",
          "family2",
          "Add the selected list membership to a campaign with explicit engine, country, language and device. Duplicate submission is idempotent."
        ],
        [
          "family2",
          "serp",
          "serp-detail",
          "Open the matching date and keyword; show ten organic slots and separate features. shomaran.com occupies slots 7 and 10. Back restores campaign and date."
        ]
      ]
    },
    {
      "title": "Domain → keyword gap → competing page",
      "steps": [
        [
          "family3",
          "gap",
          "family7",
          "Carry the owned target and US scope; choose rival hosts, the same corpus, date and depth."
        ],
        [
          "family7",
          "competing-page",
          "competitor-detail",
          "Open the rival result from an exclusive query. Show its source capture, rank and URL; a missing crawl is marked unavailable. Back restores target set and gap filters."
        ]
      ]
    },
    {
      "title": "Audit → affected URL → finding → rerun",
      "steps": [
        [
          "family0",
          "audit-open",
          "family1",
          "Select the project audit card and its run. If the audit is unavailable, choose setup or a saved run."
        ],
        [
          "family1",
          "affected-url",
          "page-evidence",
          "Select a rule and an affected URL; inspect response, canonical and run evidence."
        ],
        [
          "page-evidence",
          "finding",
          "finding-review",
          "Save the disposition against the project, rule and URL. A repeat observation reuses the identity."
        ],
        [
          "finding-review",
          "rerun",
          "run-comparison",
          "Rerun the same target and compare it to the original. A formerly affected page absent from the second sample remains unassessed."
        ]
      ]
    }
  ],
  "details": {
    "serp-detail": "Dated SERP and raw organic slots",
    "competitor-detail": "Observed competing URL and its page snapshot",
    "page-evidence": "Page response and extraction evidence",
    "finding-review": "Project finding and review decision",
    "run-comparison": "Comparable audit runs and coverage changes"
  },
  "familyByMenu": {
    "Project overview": "family0",
    "Site Audit": "family1",
    "Position Tracking": "family2",
    "Domain Overview": "family3",
    "Organic Rankings": "family4",
    "Top Pages": "family5",
    "Compare Domains": "family6",
    "Keyword Gap": "family7",
    "Backlink Gap": "family8",
    "Keyword Overview": "family9",
    "Keyword Magic Tool": "family10",
    "Keyword Magic Tool 2.0": "family11",
    "Keyword Strategy Builder": "family12",
    "Saved Keywords": "family13",
    "Topic Research": "family14",
    "SEO Content Template": "family15",
    "SEO Writing Assistant": "family16",
    "Sources Overview": "family17",
    "Backlink Analytics": "family18",
    "Referring Domains": "family19",
    "Backlink Audit": "family20",
    "On Page SEO Checker": "family21",
    "Sensor": "family22",
    "Domain Rank (Semrush Rank reference)": "family23",
    "Organic Rankings 2.0": "family24",
    "SEOquake": "family25",
    "Organic Traffic Insights": "family26",
    "Link Building": "family27",
    "Projects": "projects",
    "Dashboard": "family0",
    "Backlinks": "family18",
    "Semrush Rank": "family23"
  },
  "wires": {
    "40": {
      "caption": "Dashboard · archived project and fallback",
      "head": "samatoos.ir · Worldwide · 1 Dec 2026",
      "note": "The requested Iranian market fell back to Worldwide. Keep the effective scope attached to each downstream report.",
      "cards": [
        [
          "Organic traffic",
          "96"
        ],
        [
          "Organic keywords",
          "101"
        ],
        [
          "Authority Score",
          "9"
        ],
        [
          "Referring domains",
          "440"
        ]
      ],
      "headers": [
        "Panel",
        "Evidence and handoff"
      ],
      "rows": [
        [
          "Site Health",
          "Project audit unavailable in the saved audit list. Open setup or a saved run."
        ],
        [
          "Position Tracking",
          "Open the campaign with its own market and date."
        ]
      ]
    },
    "42": {
      "caption": "Site Audit · captured project list",
      "head": "Site Audit     |     Create project     |     Filter by project",
      "note": "Open a dated run only if one exists. The proposed DS detail has Overview, Findings, Pages and Exports.",
      "cards": [],
      "headers": [
        "Project",
        "Last update",
        "Pages crawled",
        "Site health"
      ],
      "rows": [
        [
          "samatoos.ir",
          "Data is unavailable",
          "—",
          "—"
        ]
      ]
    },
    "22": {
      "caption": "Keyword Overview · archived market observation",
      "head": "اتوماسیون اداری · United States · Desktop · 9 Dec 2026",
      "note": "Country volume, worldwide volume and provider difficulty have separate definitions. Organic results retain their original slots.",
      "cards": [
        [
          "US volume",
          "50"
        ],
        [
          "Global volume",
          "470"
        ],
        [
          "Keyword difficulty",
          "4%"
        ],
        [
          "Intent",
          "Informational"
        ]
      ],
      "headers": [
        "Organic slot",
        "Observed URL or host"
      ],
      "rows": [
        [
          "1",
          "www.faragostar.net/automation/"
        ],
        [
          "7",
          "shomaran.com"
        ],
        [
          "10",
          "shomaran.com (same URL as slot 7)"
        ]
      ]
    }
  },
  "openQuestions": [
    [
      "Backlinks · Best",
      "Which eligible link represents a referring domain, and can table sorting change it?",
      "Compare a source with two eligible links before and after switching the one-per-domain filter and sort order."
    ],
    [
      "Visual baselines",
      "Pixel positions, responsive breakpoints, interactions behind menus and gated dialogs have not been verified.",
      "Render each frozen state at recorded zoom and viewport; compare geometry and open states with the future DS shell."
    ],
    [
      "Site Audit",
      "The captured project has no audit results. DS has its own run explorer; visual equivalence of the inner reports is open.",
      "Use the official overview and a populated project capture to settle the inner tabs."
    ],
    [
      "Opaque controls",
      "Icon-only, generic options, unlabeled JS anchors and control effects not recoverable from static markup need specific evidence.",
      "Inspect one control at a time with its report state and record destination, changed data, return context and expected side effects."
    ],
    [
      "Data parity",
      "National volume, authority, broad backlink coverage and AI answer history require a measurable source or documented model.",
      "Track coverage by dataset and market independently of route, interface and workflow checks."
    ]
  ]
};
