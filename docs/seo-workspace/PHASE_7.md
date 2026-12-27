# Phase 7 · Editorial workflow

See [W6](W6.md) for versioned plans, favorites, formatting and restore controls. Use [manual cases 13–17](TEST_LOG.md) with the [synthetic SERP bundle](example-editorial.json).

Strategy groups exact queries within a single project, bundle, UTC day, engine, verified market, language, device and depth. At least two shared organic URLs and Jaccard similarity of 0.5 connect a pair. Connected components can contain indirect relationships. Expand a pair to inspect the shared URLs. The page map and table use the same membership. An assignment appears when a draft is created with those exact terms and snapshot. Editing the phrase set creates a custom brief.

Topic Research reads project Search Discovery captures or saved question exports. A cycle terminates expansion. The tree is bounded at 200 nodes and six levels. Only selected evidence is added to the shared brief. The template accepts up to 50 phrases. A saved project WordPress inventory can suggest existing URLs. No editor or checker action writes to WordPress.

The template matches exact canonicalized result URLs to a selected complete HTML response. SERP and crawl dates remain separate. Draft evidence includes query and capture IDs, source rows, selected page excerpts and token counts. A missing crawl is unknown. Reference lengths are descriptive. A matched comparison requires both URLs to rank for the same query in the selected sample.

Each save appends a project-scoped SQLite revision unless the text is unchanged. The editor waits 900 ms after typing before attempting autosave. Wait for Saved before closing. A conflict preserves the local text for copying. Older revisions are read-only and can be downloaded. The editor checks normalized title and body phrases and flags sentences over 30 tokens. It does not evaluate factual accuracy, plagiarism or AI authorship.

The checker evaluates saved crawl observations independently of drafts. Recheck using a newer crawl and an earlier baseline. A missing or truncated page cannot establish an improvement. A snapshot lacking technical checks cannot clear a prior audit finding. Accepted tasks remain manual. A change in the checker is not a ranking attribution.

Run tests/test_editorial.py with the SR checkout installed in the active environment. If an older installed CLI reports a newer database, update that environment with uv sync --extra google. Do not remove the database.
