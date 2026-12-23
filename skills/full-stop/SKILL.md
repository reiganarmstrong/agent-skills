---
name: full-stop
description: "Autonomously implement, prove on the real interface, review, open/update a draft PR, and babysit CI and review threads until green—then stop for author review and manual merge."
disable-model-invocation: true
---

# Full Stop

End-to-end autonomous delivery through a green, review-ready **draft** pull request, with **author review and manual merge**.

> Adapted from T-Stack's `full-stop` and `babysit-pr` (MIT, Theo Browne / `t3dotgg/tstack`), built on top of this repo's `implement-spec` and `verify-<app>` workflow.

## Authorization & hard boundaries

Invoking `/full-stop` explicitly authorizes:
- implementing and verifying the change via `implement-spec` (prompt, spec, or spec + tickets);
- pushing the feature branch to the remote (including `--force-with-lease` on the feature branch after a rebase onto base);
- opening or updating a pull request and responding to CI checks and review comments.

Hard boundaries (never cross without separate explicit user authorization):
- **Never merge** the PR and **never enable auto-merge**.
- **Never push** directly to `main`, `master`, or other shared/protected branches.
- **Never deploy**, run production migrations, or mutate production/external user data.

## Process

### 1. Implement, review, and prove locally

Run the full `implement-spec` workflow (Steps 1–7): normalize input, route execution mode (Direct / Sequential slices / Parallel graph), prove each unit and the final integrated `HEAD` through `verify-<app>`, and complete the bounded review loop.

Do not open or mark a PR ready for review if required journeys are failing or unverified, tickets are blocked, or material review findings remain unresolved.

### 2. Push and open/update the PR

1. Push the feature branch to `origin`.
2. Open a new **draft** PR against the target base branch (or update the existing PR for this branch, keeping it in draft unless the user explicitly asked to mark it ready). Keeping it as a draft signals to teammates that the agent opened it and it still needs the author's review first.
   - Write a clear, plain-English title and summary for all teammates reviewing the diff (follow the `pr` skill's voice/structure when writing or updating the PR description, without hype or unverified claims). Keep agent-to-author **Decisions & Assumptions** out of the PR description—surface those in the AI chat handoff instead.
   - Link the PR via the harness's PR tool if available (e.g. `link_pull_request` / `pull_request_create` with `draft: true` in T3 Code; `gh pr create --draft` / `gh pr edit` otherwise).

### 3. Babysit CI and reviews through readiness

Use a bounded iteration budget (default **3 cycles** after initial push):

1. **Watch live forge state:**
   - In **T3 Code**: use `pull_request_*` tools and `watch_pull_request` (end turn to wait reactively—never use `sleep`, polling loops, or `gh --watch`).
   - **Outside T3 Code**: check live forge status via `gh pr view` / `gh pr checks` (or the repo's forge CLI) with reasonable backoff; never spin in a tight loop.
2. **Inspect failures and comments:**
   - For failing required CI checks: read the actual CI logs, distinguish real regressions from infra flakes (re-run only confirmed flakes), and fix real failures.
   - For review comments (human or automated review bots): verify each comment against the code and work contract. Fix genuine issues; reply concisely when a suggestion is incorrect or out of scope.
   - If the base branch moved and the PR has conflicts or requires an up-to-date branch: rebase/update from base and push with `--force-with-lease` (feature branch only).
3. **Re-prove after substantive changes:**
   - Any substantive code or rebase change invalidates prior verification evidence. Re-run affected tests, re-run affected `verify-<app>` journeys (independent verification on the new `HEAD`), push the updated head, and re-check live forge state.
4. **Stop conditions:**
   - **Ready:** Draft PR is open (kept in draft unless the user explicitly asked to mark it ready), mergeable, up-to-date with base, all required CI checks are green on the latest pushed `HEAD` SHA, all genuine review findings are resolved, and independent runtime proof matches the pushed `HEAD` SHA.
   - **Draft-gated CI:** If the repo skips required CI checks on draft PRs (e.g. `if: !github.event.pull_request.draft` or `ready_for_review` triggers), do **not** treat zero checks as green CI and do **not** silently mark the PR ready for review (which pings teammates before author review). Run the equivalent local checks, keep the PR in draft, and note in the chat handoff that remote CI is waiting on `ready_for_review`.
   - **Blocked:** Missing external approval/permission, failing prerequisite, unresolvable merge conflict, or exhausted iteration budget. Unwatch the PR (if watching) and report the exact blocker rather than looping.

### 4. Handoff

Before replying, call `unwatch_pull_request` if you were watching the PR. Report:
- PR URL, branch, base, and exact pushed `HEAD` SHA;
- Live CI and review status on that SHA;
- Independent runtime verification results and evidence paths keyed to that SHA;
- **Decisions & Assumptions** made mid-run (in this chat handoff only—highlighting any **consequential** assumptions prominently), any remaining risks or `blocked` items, and confirmation that the **draft PR is left for your review and merge**.
