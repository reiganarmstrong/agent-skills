---
name: to-tickets
description: Break a plan, spec, or the current conversation into a set of local tracer-bullet tickets, each declaring its blocking edges.
disable-model-invocation: true
---

# To Tickets

Break a plan, spec, or conversation into a set of **tickets**: tracer-bullet vertical slices, each declaring the tickets that **block** it.

Write tickets as local markdown files inside the repo's gitignored `.git` directory: `<git-common-dir>/scratch/<feature-slug>/issues/<NN>-<slug>.md` (resolve `<git-common-dir>` with `git rev-parse --git-common-dir`, which is `.git` in a standard checkout and shared across worktrees), using `Status: ready-for-agent`.

## Process

### 1. Gather context

Work from whatever is already in the conversation context. If the user passes a spec path as an argument, read it in full.

### 2. Explore the codebase (optional)

If you have not already explored the codebase, do so to understand the current state of the code. Ticket titles and descriptions should match the codebase's existing types/naming and respect `AGENTS.md` (if present).

Look for opportunities to prefactor the code to make the implementation easier. "Make the change easy, then make the easy change."

### 3. Draft vertical slices

Break the work into **tracer bullet** tickets.

<vertical-slice-rules>

- Each slice cuts a narrow but COMPLETE path through every layer (schema, API, UI, tests): vertical, NOT a horizontal slice of one layer
- A completed slice is demoable or verifiable on its own
- Each slice is sized to fit in a single fresh context window
- Any prefactoring should be done first

</vertical-slice-rules>

Give each ticket its **blocking edges**: the other tickets that must complete before it can start. A ticket with no blockers can start immediately.

**Wide refactors are the exception to vertical slicing.** A **wide refactor** is one mechanical change (rename a column, retype a shared symbol) whose **blast radius** fans across the whole codebase, so a single edit breaks thousands of call sites at once and no vertical slice can land green. Don't force it into a tracer bullet; sequence it as **expand–contract**. First expand: add the new form beside the old so nothing breaks. Then migrate the call sites over in batches sized by blast radius (per package, per directory), each batch its own ticket blocked by the expand, keeping CI green batch to batch because the old form still exists. Finally contract: delete the old form once no caller remains, in a ticket blocked by every migrate batch. When even the batches can't stay green alone, keep the sequence but let them share an integration branch that all block a final integrate-and-verify ticket; green is promised only there.

### 4. Quiz the user (standalone mode)

Present the proposed breakdown as a numbered list. For each ticket, show:

- **Title**: short descriptive name
- **Blocked by**: which other tickets (if any) must complete first
- **What it delivers**: the end-to-end behaviour this ticket makes work

Before asking for approval, verify that every item in the spec's `Requirements & Constraints` (or settled decisions from the conversation) is covered by at least one ticket's acceptance criteria. Note the mapping briefly and call out anything uncovered rather than dropping it silently.

Ask the user:

- Does the granularity feel right? (too coarse / too fine)
- Are the blocking edges correct: does each ticket only depend on tickets that genuinely gate it?
- Should any tickets be merged or split further?
- Is anything from the spec missing from the tickets?

Iterate until the user approves the breakdown.

**Orchestrated / headless mode:** When invoked internally by `implement-spec` (or `full-stop` / `full-send`), skip the interactive quiz. Automatically verify that every requirement is covered by at least one ticket's acceptance criteria, keep only minimal genuine blocking edges, and default to a single slice (or recommend Direct/Sequential mode back to the orchestrator) when work is tightly coupled rather than splitting horizontally.

### 5. Write the tickets

Write one file per ticket under `<git-common-dir>/scratch/<feature-slug>/issues/<NN>-<slug>.md` (resolve `<git-common-dir>` with `git rev-parse --git-common-dir`, i.e., `.git/scratch/<feature-slug>/issues/<NN>-<slug>.md`), numbered from `01` in dependency order (blockers first). If the spec came from `<git-common-dir>/scratch/<feature-slug>/spec.md`, reuse the same `<feature-slug>`. Use the `<local-ticket-template>` below: one ticket per file, never a single combined file.

If the spec calls for a lint rule or a one-line `AGENTS.md` invariant, include it as an acceptance criterion on the ticket that introduces that boundary rather than creating a separate ticket.

Work the **frontier**: any ticket whose blockers are all done. For a purely linear chain that means top to bottom.

<local-ticket-template>

# <NN>: <Ticket title>

**What to build:** the end-to-end behaviour this ticket makes work, from the user's perspective, not a layer-by-layer implementation list.

**Blocked by:** the numbers/titles of the tickets that gate this one, or "None (can start immediately)".

**Status:** ready-for-agent

- [ ] Acceptance criterion 1
- [ ] Acceptance criterion 2

</local-ticket-template>

Avoid specific file paths or code snippets: they go stale fast. Exception: if a prototype produced a snippet that encodes a decision more precisely than prose can (state machine, reducer, schema, type shape), inline it and note briefly that it came from a prototype. Trim to the decision-rich parts, not a working demo, just the important bits.
