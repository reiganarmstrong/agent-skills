---
name: full-send
description: "Autonomously implement, prove on the real interface, review, open/update a PR, babysit CI and review threads, and merge once every gate passes on the latest HEAD."
disable-model-invocation: true
---

# Full Send

End-to-end autonomous delivery through **verified merge**, only after every proof, review, and CI gate passes on the latest pushed `HEAD`.

> Adapted from T-Stack's `full-send` (MIT, Theo Browne / `t3dotgg/tstack`), layered strictly on top of `full-stop` and `implement-spec`.

## Authorization & hard boundaries

Invoking `/full-send` explicitly grants all authorizations of `full-stop` **plus** authorization to **merge the pull request** once the merge gate below passes.

Hard boundaries (never cross without separate explicit user authorization):
- **Never merge** if any gate below is red, pending, stale, unverified, or blocked.
- **Never bypass** branch protection, required reviews, or required status checks (`--admin` or equivalent is forbidden).
- **Never push** directly to `main`, `master`, or other shared/protected branches.
- **Never deploy**, run production migrations, or mutate production/external user data.

## Process

### 1. Execute `full-stop` end-to-end

Follow `full-stop` completely (which runs `implement-spec` Steps 1–7, pushes the feature branch, opens/updates the PR, and babysits CI + review threads through readiness). Exception: when there are **no consequential mid-run assumptions**, open the PR as ready for review (non-draft) so required CI checks and review bots run before the merge gate; keep it as a **draft** if downgrading to `full-stop`.

### 2. Enforce the merge gate on the latest pushed `HEAD`

Confirm **every** condition holds for the exact `HEAD` SHA currently on the PR:

1. **Scope & tickets:** All requirements are covered and zero local tickets are `blocked`.
2. **Fresh independent proof:** Independent `verify-<app>` runtime proof passed on this exact `HEAD` SHA (no substantive commits or rebases happened after verification).
3. **Reviews clean:** Bounded code review loop finished cleanly (not by exhausting budget) and no unresolved material review comments or requested changes remain on the PR.
4. **Live forge green:** All required CI checks are green on this exact `HEAD` SHA, and the PR is mergeable and up-to-date with its base branch.
5. **Repo policy respected:** Required human approvals (if enforced by branch protection) are present; if a required human approval is missing, stop and hand off instead of waiting forever or bypassing.
6. **No unapproved consequential assumptions (auto-downgrade rule):** If the run had to make any **consequential** mid-run assumption while unattended (product behavior, schema/API contract, etc.), **do not stall and do not auto-merge**—finish the build, verification, **draft** PR, and CI babysitting, then **downgrade to `full-stop`** and flag the assumption(s) prominently in the **AI chat handoff** (not the public PR description) for author review and manual merge.

### 3. Merge and report

1. If the PR is still a draft and every gate above passed, mark it ready for review, then merge using the repo's default/preferred merge strategy (via the harness's PR tool if available, otherwise `gh pr merge`). Clean up the remote feature branch if the repo convention does so.
2. Unwatch the PR (if watching) and clean up any leftover temporary worktrees.
3. Report:
   - PR URL, merged commit SHA, base branch, and tested `HEAD` SHA;
   - Runtime verification summary and evidence paths;
   - CI/review resolution summary and any remaining follow-ups or risks.

If any gate fails or blocks, **do not merge**—stop, unwatch, and report the exact failing gate and current PR state.
