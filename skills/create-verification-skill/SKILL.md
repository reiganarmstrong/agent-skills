---
name: create-verification-skill
description: "Generate a project-local verify-<app> skill that launches the real app, drives it the way a user does, and captures proof, confirmed with the user before it is written and after it is proven. Use for /create-verification-skill, \"make a verify skill for this repo\", or when implement-spec finds no verify-* skill."
---

# Create a verification skill

Adapted from pstack's `create-verification-skill` (MIT, Lauren Tan; see `LICENSE.txt`), with two user checkpoints and a commit-or-local choice added.

Every project needs a scripted way to drive the real app and prove behavior: launch it, use a feature the way a user would, and capture evidence. This skill generates that as a project-local skill named `verify-<app>`. Write it for the next agent, not for a human: it will be read cold, mid-task, by an agent that has never seen the app. `implement-spec` follows it to check each spec on the real interface.

First check whether one already exists: `.agents/skills/verify-*/SKILL.md`, `.claude/skills/verify-*/SKILL.md`, or `<git-common-dir>/scratch/verify-*/SKILL.md` (`<git-common-dir>` is `git rev-parse --git-common-dir`). If one does, stop and report its path instead of generating a second—never blindly regenerate an existing harness.

## Orchestrated / unattended safe mode

When invoked internally by `implement-spec` (or `full-stop` / `full-send`) because no `verify-*` skill exists yet:
- Use known repo conventions and strictly isolated, non-production defaults (dedicated ports, temp data dirs, local/stubbed external boundaries).
- Default **storage** to **Local** (`<git-common-dir>/scratch/verify-<app>/`) so no unexpected repo files are committed without user approval; offer promotion to `.agents/skills/` at handoff.
- Skip the routine Step 2 and Step 5 user checkpoints. Ask the user **only** if safe verification is impossible without missing credentials, an unsafe/production-only environment, or a consequential boundary that cannot be inferred safely.
- **Never skip proof or safety:** you must still write the Never rules first, run Step 5 (launch, doctor, drive one feature, capture evidence, clean up, verify evidence persists) before trusting the harness, and report `blocked`/`unverified` if only production or real user data can exercise the app.

## 1. Interview the repo, not the user

Answer these from the codebase. Only ask the user what you cannot observe:

- **Surface:** what does a user actually touch? A web UI, a CLI/TUI, a desktop app, an API, a library, infrastructure? A repo can have several; pick the primary one and note the rest.
- **Run:** how does the app start locally? Prefer the repo's own documented command (package scripts, Makefile, README, CI jobs). Note ports, env vars, seed data, auth.
- **Drive:** how can an agent use it programmatically? Existing harnesses first: Playwright/Cypress specs, expect scripts, PTY helpers, curl-able endpoints, a debug port. Only then pick a generic recipe: browser automation for web, a tmux/PTY session for CLI/TUI, plain HTTP for services, `plan`/dry-run output for infrastructure.
- **Observe:** what evidence can be captured? Screenshots, terminal transcripts, response bodies, logs, exit codes, files written, DB state, plan output.
- **Isolate:** can a verification instance run beside the user's own (ports, data dirs, profiles)? If not, the generated skill must refuse to drive a shared instance.
- **Danger:** what must verification never do? Typical answers: never `terraform apply` or deploy, never use production credentials or accounts, never send real email/payments/messages, never touch the user's running dev instance or real data dirs.

If the checkout doesn't build or start as-is, fix that first or report it precisely before generating. A skill written against a broken base teaches wrong steps.

## 2. Checkpoint: confirm the plan with the user

Present a short plan and wait for approval before writing anything:

- Surface, launch command, readiness signal, drive method, evidence, cleanup.
- The **never-do list** from the Danger question, stated as hard rules.
- **Storage choice**, defaulting to commit:
  - **Commit** (default): `.agents/skills/verify-<app>/`, plus a relative symlink `.claude/skills/verify-<app>` → `../../.agents/skills/verify-<app>` so Claude Code finds it. Anything specific to this machine (local paths, personal cloud profiles, ports particular to this setup) goes in a gitignored `verify-<app>/local.env` that the skill sources; add it to `.gitignore`. Nothing near credentials is ever committed.
  - **Local**: `<git-common-dir>/scratch/verify-<app>/`, never committed. Suggest this for team repos where agent skills would be unwelcome clutter.

Apply the user's corrections and re-confirm if they changed anything material.

## 3. Generate the skill

Write `verify-<app>/SKILL.md` at the chosen location, with YAML frontmatter (`name: verify-<app>` and a `description` naming the app, the surface, and when to use it) and these sections, each grounded in what step 1 found. No placeholders.

- **Never:** the approved never-do list, first, as hard rules.
- **Launch:** the exact command that starts the app for verification and how to tell it is ready. It must reach a usable state from an empty data dir, including migrations and seed data. Ready means usable, not just that a process answers. Include teardown. For a short-lived CLI, launch means build or install once, then run each drive in its own isolated session.
- **Doctor:** one read-only check that answers "is this instance worth driving?": process up, right build, port owned by this run, auth valid. Run it first, and again whenever anything looks off.
- **Drive:** the harness recipe with real selectors and commands from this repo, not examples. Prefer stable handles (ARIA labels, data attributes, prompt strings, routes) over coordinates and tab order.
- **Evidence:** what to capture and where it goes (outside the repo or in a gitignored path). Proof standards: use the real user path, not internal setters or test-only endpoints; capture the action and the resulting state; verify side effects (files written, rows inserted, messages queued) as well as what is visible; mock only where a production boundary already isolates an external system. When the safe path is a dry-run, confirm what it actually skips by observing (files, network, git refs) rather than trusting its name.
- **Cleanup:** tear down only what this run started; never kill by process name. Cleanup removes instances and scratch state, never the evidence.
- **Helpers:** any script the skill ships is executable and its invocation appears in the skill body.

## 4. Seed the feature map

Create `verify-<app>/features/README.md` plus one file per user-facing feature (start with the top 3–5, from routes, commands, menus, or docs). Follow the shape in [`references/feature-map-example/`](references/feature-map-example/): a README with baseline preconditions, driving conventions, proof rules, and an index, then one file per feature with exactly four H2s: `Sub-features`, `How to get to it (user POV)`, `Driving it with <harness>`, `Gotchas`. Each file says, from the user's point of view, what the feature is, how to reach it, how to drive it, and what observable end state proves it works. If seed data lacks a precondition a journey needs, the journey fails and the reason goes in `Gotchas`. Never weaken a journey to make it pass.

## 5. Prove it, then checkpoint with the user

Run the generated skill end to end once: launch, doctor, drive ONE mapped feature, capture evidence, clean up. After cleanup, confirm the evidence still exists at its named location. Fix what fails, running cleanup after every failed attempt so nothing strands processes or ports. A skill that was never run is a draft, not a deliverable.

Then show the user the commands run, the evidence captured, and where it lives, and ask whether this is a fair stand-in for how they would check the app by hand. Apply corrections and re-prove anything you changed.

## 6. Finish

- **Commit** choice: commit the skill directory, the `.claude/skills` symlink, and the `.gitignore` entry as one focused commit (e.g. `chore(agents): add verify-<app> skill`). Never commit `local.env` or evidence.
- **Local** choice: write nothing outside `<git-common-dir>/scratch/`.

Report the path, the storage choice, and the proven feature.
