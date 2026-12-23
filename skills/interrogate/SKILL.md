---
name: interrogate
description: "Use for 'interrogate', 'adversarial review', 'multi-model review', 'challenge this', 'stress test this code', 'find blind spots', or 'tear this apart'. Adversaries try to break a change, and only findings proven by an actual run survive."
---

# Interrogate

Adversaries try to break a change. A finding survives **only** when a real run proves it. Report verified findings; do **not** apply fixes.

## 1. Frame

- **Scope:** Whatever the user or calling orchestrator names (e.g. an explicit `<base>` ref); otherwise the branch diff from its merge-base with the base branch through the working tree (`git diff <base>...HEAD` plus any uncommitted changes).
- **Intent:** Restate in 2–4 plain sentences what the change is supposed to accomplish, based on the caller's inline work contract or spec pointer (when invoked by `implement-spec`, `full-stop`, or `full-send`, use the supplied contract/spec directly without pausing), the user's message, local spec (if present under `<git-common-dir>/scratch/`), commits, and PR description. Only ask the user before fanning out if the intent is genuinely ambiguous.

## 2. Fan out

Launch **2 adversarial reviewers in parallel**, adapting to the current harness:

- **Cross-model with isolated worktrees (e.g. T3 Code `delegate_task`):** Call `orchestrator_capabilities` once and pick two distinct model families if available (otherwise two independent runs). Launch each with `isolation: "worktree"`. Note: worktrees start from `HEAD`, so if there are uncommitted changes, either warn the user or include the uncommitted diff in the brief.
- **Native subagents sharing the workspace (e.g. OpenCode `task` with `subagent_type: general`, Claude Code `Agent`, Codex `spawn_agent`):** Launch 2 parallel subagents with complementary adversarial lenses so they don't duplicate effort:
  - **Adversary 1 (Inputs & failure paths):** boundary values, malformed/empty inputs, error handling, edge cases, and subtle logic bugs.
  - **Adversary 2 (State & contracts):** state transitions, concurrency/ordering, callers/integration boundaries, backwards compatibility, and spec/intent violations.
  - Instruct both to put any repro scripts in `/tmp` (never modify tracked files or leave files behind in the repo).
- **Fallback (no subagent tool):** Run both adversarial passes directly, keeping repro scripts in `/tmp`.

Give every adversary the scope, the intent, and this brief:

> Break this change. Prove each finding with a real run against the actual code—a failing test, a small repro script, or command output showing wrong behavior. Keep repro files isolated (in your own worktree or `/tmp`) and do not leave edits in the repo. For each finding report: title, exact command to reproduce, actual output, and what the intent requires instead. Leave out anything you did not run—no style, naming, structure, or hypothetical risks. "No findings" is a valid result.

## 3. Verify

Re-run each reported finding's command locally to confirm it reproduces:

- **Keep** a finding only when the command reproduces the failure and the failure genuinely breaks the stated intent.
- **Drop** anything that fails to reproduce, relies on a broken repro, or doesn't violate the intent.
- **Merge** findings that share the same root cause.
- Clean up any temporary repro scripts before replying.

## 4. Output

- **Intent:** The plain-English restatement.
- **Findings:** For each verified finding: title, exact command, observed output, how it breaks the intent, and which adversary found it. Say **"No verified findings"** if none survive.
- **Dropped:** Count of dropped findings per adversary and a one-line reason for each.
