---
name: implement-spec
description: "Implement the result of /to-spec and /to-tickets in code."
disable-model-invocation: true
---

You have been provided a spec. This spec should have tickets associated with it, describing how to implement the spec.

Read the spec and tickets from local markdown files under `<git-common-dir>/scratch/<feature-slug>/` (`spec.md` and `issues/<NN>-<slug>.md`, where `<git-common-dir>` is `git rev-parse --git-common-dir`). These files live in the shared git dir, not the working tree: every worktree sees the same copy, and they are never committed.

You, the orchestrator, own ticket state. Implementer subagents never edit a ticket file. A ticket becomes `resolved` only when its work has merged into the integration branch (step 5).

The goal is the entire spec implemented on a single **integration branch**, with every local ticket marked `resolved`.

The tickets are not a list of steps. They are a **task graph** with blocking relationships between them. This means there is always a **frontier** of tickets which are ready to be grabbed.

Communication to and from subagents should be sparse. Communicate primarily through **context pointers**: to the spec, tickets, research notes, and previous commits. Don't duplicate information already available via pointers.

**Implementer subagents** should be run in the background where possible for maximum concurrency.

## Steps

1. Read the spec and tickets to understand the task graph.

   Then locate the repo's verification skill: `.agents/skills/verify-*/SKILL.md`, `.claude/skills/verify-*/SKILL.md`, or `<git-common-dir>/scratch/verify-*/SKILL.md`. Record its path as a context pointer for step 12; if none exists, it is created in step 3.

2. (optional) Use an **exploration subagent** to conduct any exploration required by the tickets - relevant codebase files or external documentation. Ensure the exploration subagent can save files - it should save its markdown notes in a directory outside the repo, accessible by all future subagents. This lets **implementer subagents** focus on implementation rather than exploration.

3. Create the integration branch. If the user asks for a PR, open a draft PR after the first merge in step 5 (a branch with no commits ahead of main can't open one). If step 1 found no verify skill, call the Skill tool with `create-verification-skill` on the integration branch now, before any ticket starts, while the user is present for its checkpoints; its commit (if the user chooses to commit it) lands on the integration branch, so every implementer worktree inherits it.

4. Use **implementer subagents** to implement each ticket, each in its own worktree on its own branch. Each implementer subagent:
   - confirms its worktree is based on the integration branch before starting, and resets onto it if not;
   - calls the Skill tool with `tdd` to build the ticket. Tell it the seams in the spec's `Testing Decisions` are already confirmed with the user, so it tests only at those seams and never stops to ask. If the ticket truly needs a seam the spec does not list, it reports that as a blocker instead of inventing one;
   - merges the integration branch tip into its own branch before reporting done

5. Once an **implementer subagent** completes, merge its work to the integration branch with a **merger subagent**. After the merge lands, check off the ticket's acceptance criteria the merged work demonstrates. Set `Status: resolved` and append the merge commit under `## Comments`. If any criterion is unmet, or the worker reported a blocker, set `Status: blocked` with a one-line reason instead, and leave its dependents off the frontier.

6. If this changes the **frontier** of available tickets, kick off more **implementer subagents** to work on the new tickets. This allows for maximum concurrency.

7. Once all tickets are complete, use a single **implementer subagent** on the integration branch to call the Skill tool with `lean-integration-tests` against the base branch, consolidating the new tests into a lean end-to-end suite and committing the result.

8. Call the Skill tool with `deepen-codebase-headless` on the integration branch against the base branch (passing the spec pointer), to iteratively find and apply any **Strong** architectural deepening improvements via subagents while keeping all tests green.

9. Call the Skill tool with `interrogate` on the integration branch against the base branch, passing the spec pointer as the stated intent so it does not need to ask. It reports only findings proven by a real run and applies no fixes. If the branch changes a shared contract (a data format, DB schema, public API, wire format, or config read elsewhere), also call the Skill tool with `blast-radius` on the same diff; otherwise skip it.

10. Call the Skill tool with `code-review` on the integration branch, passing the spec pointer.

11. Fix every verified finding from steps 9 and 10 in a single **implementer subagent**. Add each regression test as a case or assertion in the lean integration suite from step 7, at the public boundary; do not create new granular test files. Keep the full suite green and commit.

12. Verify the finished behavior on the real interface, in a single **implementer subagent** that reads and follows the verify skill from step 1 (its Never rules, Launch, Doctor, Drive, Evidence, Cleanup). Drive each item in the spec's `Verification` section (or, if it has none, each `Requirements & Constraints` item) the way a user would, and report each as pass or fail with the commands run and evidence captured. A passing test suite is not evidence here. Then:
    - Add or update the feature map entry for what this spec delivers, following the map's own README contract, so the map grows with each spec.
    - If a drive fails because the verify skill itself is out of date (a changed command, selector, or port), fix the skill and re-drive. If it fails because the app is wrong, fix it the same way as step 11 and re-verify. Never weaken a journey to make it pass.
    - If an item can't be exercised on the real interface, report it as unverified with the unmet prerequisite rather than marking it passed.
    - If the verify skill is committed (under `.agents/skills/`), commit its changes as a separate commit. Never commit `local.env` or evidence.

13. Confirm every ticket is `Status: resolved`, and report any that are still `blocked` with their reasons. Mark the draft PR ready for review only if none are blocked. Then report the integration branch and the step 12 results.

14. Clean up all **implementer subagent** worktrees.
