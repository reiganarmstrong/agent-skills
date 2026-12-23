---
name: to-spec
description: "Turn the current conversation into a local spec file: no interview, just synthesis of what you've already discussed."
disable-model-invocation: true
---

This skill takes the current conversation context and codebase understanding and produces a spec. Do NOT interview the user; just synthesize what you already know.

Write the spec as a local markdown file inside the repo's gitignored `.git` directory: `<git-common-dir>/scratch/<feature-slug>/spec.md` (resolve `<git-common-dir>` with `git rev-parse --git-common-dir`, which is `.git` in a standard checkout and shared across worktrees), with `Status: ready-for-agent` near the top of the file.

## Process

1. Explore the repo to understand the current state of the codebase, if you haven't already. Match the codebase's existing types, module names, and conventions, and respect any invariants in `AGENTS.md` (if present).

2. Sketch out the seams at which you're going to test the feature. Existing seams should be preferred to new ones. Use the highest seam possible. If new seams are needed, propose them at the highest point you can. The fewer seams across the codebase, the better - the ideal number is one.

Also draft the spec's `Verification` journeys: for each requirement, what a user does on the real interface (CLI, UI, API, plan output) and what they observe that proves it works.

Check with the user that these seams and journeys match their expectations, and confirm that every decision, constraint, and edge case settled in the conversation is accounted for before writing the spec.

**Orchestrated / headless mode:** When invoked internally by `implement-spec` (or `full-stop` / `full-send`) with clear intent, skip this confirmation checkpoint and write the spec directly. Prefer existing public seams, record non-obvious assumptions under `Further Notes`, and surface only genuinely consequential open product/architecture questions to the orchestrator.

3. Write the spec using the template below to `<git-common-dir>/scratch/<feature-slug>/spec.md` with `Status: ready-for-agent` at the top and report the path.

<spec-template>

## Problem Statement

The problem that the user is facing, from the user's perspective.

## Solution

The solution to the problem, from the user's perspective.

## Requirements & Constraints

A terse, numbered checklist of every behavioral requirement, edge case, UX detail, and constraint settled during the conversation. Keep each item crisp and verifiable (no boilerplate user-story framing), and do not silently drop or summarize away decisions the user explicitly made.

## Verification

For each item in `Requirements & Constraints` (grouped where one journey covers several), the user-level journey on the real interface: the action a user takes and the observable result that proves it, as numbered items referencing the requirement numbers. No test names or internal checks; `implement-spec` drives these through the repo's `verify-<app>` skill.

## Implementation Decisions

A list of implementation decisions that were made. This can include:

- The modules that will be built/modified
- The interfaces of those modules that will be modified
- Technical clarifications from the developer
- Architectural decisions
- Schema changes
- API contracts
- Specific interactions
- Enforceable invariants: prefer encoding constraints in **types and module boundaries** first, **integration tests** for behavioral contracts, and a **lint rule** when a cross-file boundary or forbidden pattern can't be typed and the repo already has a linter. Only note a one-line `AGENTS.md` addition as a last resort for repo-wide invariants that code or tooling cannot enforce (do not create standalone docs, glossaries, or ADRs).

Do NOT include specific file paths or code snippets. They may end up being outdated very quickly.

Exception: if a prototype produced a snippet that encodes a decision more precisely than prose can (state machine, reducer, schema, type shape), inline it within the relevant decision and note briefly that it came from a prototype. Trim to the decision-rich parts, not a working demo, just the important bits.

## Testing Decisions

A list of testing decisions that were made. Include:

- A description of what makes a good test (only test external behavior, not implementation details)
- Which modules will be tested
- Prior art for the tests (i.e. similar types of tests in the codebase)

## Out of Scope

A description of the things that are out of scope for this spec.

## Further Notes

Any further notes about the feature.

</spec-template>
