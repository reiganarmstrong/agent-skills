---
name: deepen-architecture
description: Autonomous, headless architectural deepening loop scoped to a branch diff. Uses codebase-design principles via Finder and Implementer subagents to apply only Strong deepening improvements while keeping tests green, stopping when none remain or at a hard iteration cap.
---

# Deepen Architecture

Run a bounded, non-interactive architectural deepening loop on the current branch relative to a base ref. Unlike `improve-codebase-architecture`, this skill produces **no HTML reports**, runs **no interactive grilling**, and does **not** edit `GLOSSARY.md` or create ADRs.

It uses the shared vocabulary and principles from `codebase-design` (**module**, **interface**, **depth**, **seam**, **adapter**, **leverage**, **locality**, the deletion test, and `DEEPENING.md`).

## Constraints

- **Branch-scoped only**: Only deepen code introduced or materially modified in `<base>...HEAD` (plus immediate call-site updates required by a deepened module's interface). Never refactor unrelated pre-existing subsystems.
- **Behavior-preserving**: All externally observable behavior must remain intact.
- **Spec & ADR compliant**: Do not alter public interfaces explicitly required by the spec, and do not contradict ADRs in `docs/adr/`.
- **Test-gated**: The full test suite must stay green after every iteration. Never weaken or delete behavioral assertions to make a refactor pass.
- **Bounded**: Hard cap of **3 iterations**.

## Process

### 1. Pin scope and verify baseline

1. Resolve `<base>` (the base branch or commit supplied by the caller; default to the repo's default branch if omitted). Verify `git rev-parse <base>` succeeds and `git diff <base>...HEAD` is non-empty.
2. Note context pointers to pass to subagents:
   - Diff command: `git diff <base>...HEAD` and commit list `git log <base>..HEAD --oneline`.
   - Originating spec path/reference (if provided).
   - `GLOSSARY.md` and `docs/adr/` (if present in the repo).
3. Run the project's test suite once before making changes. If the baseline is failing, stop and report the failure without refactoring.

### 2. Run the Finder → Implementer loop (max 3 iterations)

Track a short list of completed refactors (commit SHA + one-line summary) across iterations so subsequent passes do not oscillate or undo earlier work.

For iteration `i` from `1` to `3`:

#### A. Finder subagent (read-only, fresh context)

Spawn a fresh read-only subagent with the context pointers from Step 1 plus the list of prior iterations' commits (if any). Instruct it to:

1. Call the Skill tool with `codebase-design` (and read its `DEEPENING.md` if needed).
2. Read `GLOSSARY.md`, relevant `docs/adr/` files, and the spec pointer (if provided).
3. Inspect `<base>...HEAD` for **Strong** deepening opportunities only:
   - Shallow pass-through modules that fail the **deletion test** (deleting them concentrates complexity rather than just moving it).
   - Fragmented cross-ticket logic where understanding one concept requires bouncing across several small modules.
   - Duplicated coordination or leaky seams across newly merged modules.
   - Pure helpers extracted solely for testability that split **locality** away from where bugs happen.
   - Hypothetical single-adapter seams (indirection with only one real adapter and no test-substitution need).
4. **Be strict about `Strong`:**
   - `"NONE"` is a good and expected outcome. Do not invent work or inflate `Worth exploring` / `Speculative` ideas to `Strong`.
   - Skip local naming/style nitpicks (leave those for `code-review`).
   - Reject anything that violates the spec, contradicts an ADR, or requires refactoring unrelated pre-existing code.
5. Return either `NONE` or up to 2–3 ranked `Strong` candidates. For each candidate include: involved files, the concrete friction, the proposed deepened module/seam, why it passes the deletion test, and confirmation that it respects the spec and ADRs.

#### B. Stop check

If the Finder returns `NONE`, exit the loop.

#### C. Implementer subagent (fresh context, on the current branch)

Spawn a fresh implementer subagent with the top `Strong` candidate from Step A (or multiple candidates only if their file footprints are completely disjoint) plus the spec pointer. Instruct it to:

1. Call the Skill tool with `codebase-design` and follow its `DEEPENING.md` guidance.
2. Implement the deepening refactor cleanly while preserving all externally observable behavior and spec-mandated public interfaces.
3. Update tests only where internal seams moved; keep all behavioral and end-to-end integration tests intact.
4. Run the full test suite (and fast lint/typecheck if configured).
5. If green, commit the result as a focused commit (e.g., `refactor: deepen <concept/module>`) and report the commit SHA and a one-line summary.
6. If tests fail and cannot be cleanly resolved while preserving behavior, revert all uncommitted changes cleanly and report `BLOCKED` with the reason.

#### D. Loop guard

- If the Implementer reports `BLOCKED`, stop the loop (do not retry the same candidate).
- If the Implementer succeeded, record the commit SHA and summary, then continue to the next iteration (up to iteration 3).

### 3. Report

Report concisely:
- Iterations run and stop reason (`no Strong candidates remaining`, `reached iteration cap (3)`, or `blocked`).
- Commits made (SHA + what was deepened).
- Final test suite status.
- Any remaining `Strong` candidates if stopped by the cap or a blocker.
