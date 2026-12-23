---
name: implement-spec
description: "Autonomously implement a prompt, spec, or spec+tickets end-to-end with adaptive routing (Direct, Sequential slices, or Parallel graph), continuous real-interface verification, and bounded independent review."
disable-model-invocation: true
---

# Implement Spec

Adaptive autonomous orchestrator for turning a clear prompt, a local spec, or a spec + ticket graph into a verified, review-ready integration branch.

> Adapted in part from P-Stack's `figure-it-out` / `shipping` playbooks (MIT) and T-Stack's `full-stop` / `sol-loop` patterns (MIT), tailored to this repo's scratch conventions and `verify-<app>` harness.

## Core invariants

- **Never weaken verification.** Passing unit tests or green CI is never proof of user-facing behavior. Prove every delivered slice and the final integrated `HEAD` on the real interface via `verify-<app>`.
- **Independent final proof & review.** Code review and final end-to-end runtime verification must be performed by an agent that did not author the implementation (or, if no subagent tool exists, a fresh verification pass following the `verify-<app>` contract strictly).
- **Local-only by default.** Never push, open a PR, merge, enable auto-merge, deploy, or touch production data unless explicitly authorized by the user (or invoked through `full-stop` / `full-send`).
- **Protect user work.** Check `git status` before touching files. If there are dirty working-tree edits, isolate from them or ask only when there is a genuine overlap with the task.
- **Orchestrator owns ticket state.** Whenever ticket files exist under `<git-common-dir>/scratch/<feature-slug>/issues/`, implementer subagents never edit them. A ticket becomes `resolved` only after its work is integrated **and** its acceptance criteria are proven on the real interface.
- **Sparse communication.** Communicate with subagents via **context pointers** (spec path, ticket path, inline work contract, verify skill path, commit SHAs) rather than pasting whole files.

## Human-in-the-loop boundary (unattended-first)

Front-load obvious checks in **Step 1** (multiple plausible specs, unclear core goal, dirty-tree overlap, missing credentials) while the user is still present. Once past Step 1, assume the user may be away and avoid pausing mid-run unnecessarily:

- **Resolve silently:** safe, reversible technical details (test seams, ticket granularity, harmless plan tweaks, local `verify-<app>` setup) using existing code, `AGENTS.md`, or a small experiment.
- **Tier 1 — Mid-run product/design edge cases (do not pause):** pick the safest, most conservative default consistent with repo conventions, continue working, and record it in a running **Decisions & Assumptions** log (what was decided, why, alternative considered, and whether it is **consequential**—i.e., affects user-visible behavior or external contracts). Surface these prominently in the AI chat handoff (never dump agent-to-author assumptions into a public PR description).
- **Tier 2 — Hard stops (never guess or bypass):** security/auth/data-loss risk, genuine overlap with uncommitted user edits, missing credentials, production-only verification prerequisites, or external actions outside authorization.
  - In **Sequential / Parallel** modes: mark only the affected slice/ticket `Status: blocked` with the exact question or unmet prerequisite, and **keep finishing all unblocked independent work**.
  - In **Direct** mode (or once no unblocked work remains): stop cleanly in a non-broken state and leave one concise, specific question plus a recommended default.

---

## Step 1: Normalize input into a work contract

Resolve `<git-common-dir>` with `git rev-parse --git-common-dir`. Inspect the repo (`AGENTS.md`, current branch, recent commits, `git status`) and normalize whichever input was provided:

1. **Prompt only** (no spec or tickets):
   - Synthesize a compact **work contract**: goal, behavioral requirements, constraints/non-goals, testing seams (preferring existing public boundaries), and concrete real-interface acceptance journeys.
   - Keep it inline in task context/checklist for Direct work; if the task is likely to span contexts, persist it via `to-spec` in **orchestrated/headless mode** to `<git-common-dir>/scratch/<feature-slug>/spec.md` without an approval checkpoint.
2. **Existing spec only** (explicit path first, otherwise matching `<git-common-dir>/scratch/<feature-slug>/spec.md`):
   - Read the full spec, preserve all settled requirements and `Verification` journeys, and check what is already implemented on the current branch.
   - Generate tickets via `to-tickets` in **orchestrated/headless mode** only if the work earns a Parallel graph (Step 2).
3. **Spec + existing tickets** (`<git-common-dir>/scratch/<feature-slug>/issues/<NN>-<slug>.md`):
   - Respect existing files, statuses, and blocking edges. Validate coverage against the spec.
   - Never overwrite existing tickets or restart `resolved` work. Only correct stale planning after verifying what has actually landed, and record the reason under `## Comments`.

## Step 2: Route execution mode automatically

Choose the lightest mode that fits real scope, coupling, risk, and context capacity (not arbitrary line counts). State the chosen route briefly and escalate or collapse dynamically if scope changes:

| Mode | Route when | Execution |
| --- | --- | --- |
| **Direct** | One coherent change, narrow scope, no meaningful independent workstreams (e.g., bug fix, small CLI/UI tweak, CI config fix). | Single owner, single branch, compact internal checklist. No ticket files, extra worktrees, or merger subagents. |
| **Sequential slices** | Multiple user-facing behaviors, shared mutable files/contracts, or work that spans contexts. | Short ordered slice plan (persisted in scratch if needed). Each slice delivers one observable behavior and proves it on the integration branch before the next starts. |
| **Parallel graph** | Multiple truly independent vertical slices with clear interfaces/dependencies, or a large spec already supplied with tickets. | Use `<git-common-dir>/scratch/<feature-slug>/issues/` tracer-bullet graph. Run disjoint ready-frontier slices in isolated worktrees (or sequentially if the harness lacks worktree isolation), integrate serially, and prove each integrated slice before resolving its ticket. Use expand–contract for wide refactors. |

Do not split horizontally just to create parallelism, and do not equate more agents or artifacts with more rigor.

## Step 3: Baseline, branch, and verification harness

1. **Branch:** Create or confirm the feature/integration branch from the intended base (recording `<base>` and starting `HEAD`).
2. **Baseline:** Run fast relevant baseline checks. For a bug fix, reproduce the failure first and record the before-state (and any pre-existing unrelated failures).
3. **Locate `verify-<app>`:** Check `.agents/skills/verify-*/SKILL.md`, `.claude/skills/verify-*/SKILL.md`, and `<git-common-dir>/scratch/verify-*/SKILL.md`. Record its path as a context pointer.
   - If none exists, invoke `create-verification-skill` in **unattended safe mode** (defaults to local scratch storage `<git-common-dir>/scratch/verify-<app>/`, isolated non-production defaults, full launch/doctor/drive/evidence/cleanup proof). Never bypass its Never rules; if only production/real data can exercise the app, stop and ask.

## Step 4: Execute with continuous verification

Every unit of work (the single change in Direct mode, each slice in Sequential mode, or each ready-frontier ticket in Parallel graph mode) follows the same contract:

1. **Implement** the smallest complete vertical change using `tdd` (in orchestrated mode: use the seams in the work contract/spec or obvious existing public seams without stopping to ask; add behavior-focused tests at the highest practical boundary).
   - In **Parallel graph** mode: each implementer runs in an isolated worktree based on the integration branch tip, merges the integration branch tip into its branch before reporting done, and a merger integrates it serially onto the integration branch.
2. **Fast checks:** Run targeted tests/linters/typechecks for the changed area.
3. **Real-interface proof:** Drive the unit's acceptance journey(s) through the `verify-<app>` skill (Launch, Doctor, Drive, Evidence, Cleanup). Capture the action, observed state, relevant side effects, commands run, and evidence paths (stored outside tracked code; cleanup must leave evidence intact).
4. **Repair loop:** If proof fails, determine whether the app or the harness is wrong, fix the root cause, and re-run the exact same journey. Never weaken a journey to pass.
   - If two attempts on the same premise fail, stop repeating—challenge the premise or switch strategy.
   - If a safe prerequisite is genuinely unavailable, record `unverified` / `blocked` with the exact unmet prerequisite rather than claiming pass.
5. **Resolve unit:** Only after the unit is integrated on the branch **and** its acceptance journey is proven, check off criteria, mark any local ticket `Status: resolved` (appending the commit SHA under `## Comments`), and advance the frontier. If unmet or blocked, mark `Status: blocked` with a one-line reason and keep its dependents off the frontier.

## Step 5: Scoped polish (conditional)

Skip both steps for small Direct changes unless genuinely warranted:

- **Test consolidation:** If multiple slices or tickets accumulated redundant granular tests, invoke `lean-integration-tests` against `<base>` to consolidate into a lean end-to-end suite while preserving regression coverage.
- **Architectural deepening:** If the change introduced significant new modules/interfaces that would benefit from deepening, invoke `deepen-codebase-headless` against `<base>` (passing the spec/contract pointer) while keeping all tests green.

## Step 6: Bounded review & fix loop

Run independent review against `<base>` and the work contract (inline contract or spec path), passing both explicitly so review skills do not pause to ask:

- **Always:** invoke `code-review` (Standards + Spec/Intent axes; read-only subagents).
- **Multi-slice, non-trivial, or high-risk changes** (auth/IAM, schemas, DB migrations, public APIs, wire formats, concurrency, security): also invoke `interrogate` (adversarial proof-by-execution), and invoke `blast-radius` whenever a shared contract changes.

Iterate with a **bounded review budget** (default **3 rounds**; up to **5 rounds** for high-risk contracts):
1. Fix every verified/demonstrable finding cleanly. Add regression assertions to the existing public-boundary test suite rather than creating redundant granular test files.
2. Re-run affected checks and affected `verify-<app>` journeys after any behavior change.
3. Re-review behavior-changing fixes.
4. **Exhausted budget is not approval:** if material findings remain when the round limit is reached, stop and report them explicitly as unresolved blockers.

## Step 7: Independent final verification & handoff

1. Run the relevant full integration/test suite on the final integrated `HEAD`.
2. In an **independent verifier subagent** (one that did not author the implementation), read and follow `verify-<app>` against the final `HEAD`:
   - Drive every journey in the spec's `Verification` section (or the work contract's acceptance journeys).
   - Update the feature map entry (following its README contract) for delivered user-facing behavior. If the verify skill is committed under `.agents/skills/`, commit skill/map updates separately; never commit `local.env` or evidence.
   - Record pass / fail / unverified per journey with commands and evidence paths keyed to the exact tested `HEAD` SHA. Any substantive edit after this invalidates the evidence and requires re-verification.
3. Clean up all temporary implementer worktrees (leaving evidence intact).
4. **Final gate:** Confirm requirements are covered, all local tickets are `resolved` (or explicitly `blocked` with reasons), tests and independent runtime proof pass on the final tested SHA, and no material review findings remain unresolved. Distinguish pre-existing failures, flakes, real regressions, and missing prerequisites clearly.

Report:
- Integration branch, base ref, final tested `HEAD` SHA, and execution mode used;
- **Decisions & Assumptions** made mid-run (calling out any **consequential** assumptions prominently at the top) and any remaining risks;
- Per-journey verification results with evidence paths;
- Ticket status summary (if tickets were used) and any `blocked` / `unverified` items with exact questions or unmet prerequisites.

If the user explicitly authorized opening a PR (or invoked via `full-stop` / `full-send`), proceed to the PR publish/babysit phase; otherwise stop here with the verified local branch.
