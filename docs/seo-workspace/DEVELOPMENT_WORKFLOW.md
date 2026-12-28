# SR development workflow

Use the [active roadmap](REMAINING_ROADMAP.md). This document changes the working method. It does not enable a scheduler, install tools, change CI configuration or grant push or spending permission.

## Deliver one user outcome at a time

1. Resume interrupted work only if it serves the active milestone. Check branch, worktree status and outstanding runs. No duplicate workers. An automation interval is never a deadline. The former R7 scale check belongs to M8 unless performance blocks the first preview.
2. Choose an inventory ID and define the starting screen, input, visible result, failure state and next action. Check the relevant saved Semrush DOM and current implementation. Reuse analysis, collectors, history and controls. Record which steps already work before writing anything. Keep the original branch of evidence accessible.
3. Implement the missing path end to end. Group related interface, analysis, storage, integration and tests together. A small local commit is fine for a reversible change. A notification, review or score update is warranted by a useful outcome, a blocker or a decision. Avoid spending a cycle on an extra tooltip, proof export or minor filter unless it unblocks the path.
4. Verify the path against independently known values. Exercise offline, empty, partial and wrong-scope cases where applicable. Keep data and UI gaps separate. A test proving arithmetic cannot prove layout fidelity. An unknown vendor interaction stays unverified. Keep this evidence compact.
5. Commit local work on SR. Use an approved checkpoint push when a complete path is ready, before a major integration or when local changes have accumulated. Ask once for a specific checkpoint if necessary. Follow an authorized push through CI and correct regressions on SR. No automatic push, merge, paid calls or change of deployment target. Continue other actionable work when an external check is unavailable.

## Verification by risk

| Trigger | Run locally | GitHub or milestone |
|---|---|---|
| Analysis or parsing change | Focused fixture tests, a known answer, failure and coverage cases | Full suite at next approved push |
| One report or route | Focused tests and affected browser journey if interaction changed. Include cross-report callers | Shared Studio check in CI |
| Shared templates, navigation, chart or table behavior | Pilot plus affected journeys, desktop and mobile, keyboard and mixed-script review. Full sweep locally only for broad risk or a private milestone without CI | Synthetic Studio regression and guide checks |
| Storage or acquisition | Isolation, invalid inputs, replay, restart, cancellation and stale results as relevant | Matrix tests. Large synthetic benchmarks at scale milestones |
| Text or planning only | Link and consistency review, whitespace check | No local application sweep |
| Help changed | Update the shared guide source. Regenerate when instructions change. Validate extracted content and structure | Visual guide review only for template/layout changes, suspected overflow or final delivery |
| Release | Local private reference review and target-host checks | Windows desktop build and smoke test by authorized dispatch or version tag |

**Current automation.** [Foundation checks](../../.github/workflows/test.yml) runs on push and pull request. Four Windows/Ubuntu and Python 3.12/3.13 test jobs, Studio synthetic browser and guide validation, lint, types, security and dependency checks. [Windows desktop](../../.github/workflows/windows-desktop.yml) is separate. Use the existing [compact check](TEST_LOG.md#developer-verification) with relevant test files. It currently also checks both guides. Inspect only the failing section of logs. Verify the remote commit hash, each job result, cancellations and skips. A green earlier run says nothing about later local commits.

**Regression from this checkpoint.** Position Changes gained a coverage table. The provider journey counted every table row. Its test now checks one ranking change, the query and both positions. Include report consumers like provider handoffs in local selection. Check the result that matters and scope selectors to the relevant element. Never weaken assertions to remove a failure.

**Planned efficiency work, no implementation yet.** Derive focused suites from changed paths plus consumers. Fallback to broader tests on unknown or shared changes. Report a single summary with failures, durations and artifact links. Add reproducible coverage arithmetic, accessibility, visual regression on synthetic data and scale benchmarks when a milestone needs them. Reuse existing tooling first. Keep private captures, tokens, production datasets and unredacted logs off CI. Use GitHub for deterministic jobs and reserve judgment of usability, data quality and reference behavior for people.

## Progress report at a checkpoint

- What can the owner do now, from which menu, with which input? Show one representative example and the main remaining friction.
- Show inventory ID, old and new evidence level, one linked proof, owner feedback if any, and what remains unverified. Report the historical rubric only when reviewed. Record meaningful regressions immediately.
- Identify the tested commit, local versus remote results and external checks. Keep detailed cases in the [developer log](TEST_LOG.md). Route user feedback to [three short journeys](OWNER_REVIEW.md). There is no routine user test quota.

## Local checkout and cleanup

The active directory is `C:\Users\ASUS\Desktop\personal\seo tools\seo-software-SR`. It is a linked worktree. The Git common directory is `v5\seo-software\.git`. Keep v5 until separation has been completed. The legacy files are not the application entry point. No active development or identified Git dependency in v2, v3, v3.1, v4 or v2.zip. This is not an inventory of their private contents.

For an eventual separately authorized cleanup, first preserve all refs, stashes, ignored project data, settings and any uncommitted files in both worktrees. Back up locally outside the old directories. Verify a standalone clone in a sibling directory with SR checked out at the intended commit, canonical remote, and its own Git directory. Reconcile local-only refs and untracked data explicitly. Recreate the environment, smoke-test launch and verify project data. Switch directories reversibly, retain a rollback copy and check that no worktree or path still points into v5 before retiring the old repository. A push of SR alone does not preserve local data or make this worktree independent.
