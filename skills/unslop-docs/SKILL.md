---
name: unslop-docs
description: "Audit agent-facing and repo prose (AGENTS.md, CLAUDE.md, README.md, docs/**): delete stale claims and code restatements, convert enforceable rules into types/lints/tests, and tighten surviving prose. Use for /unslop-docs."
disable-model-invocation: true
---

# Unslop Docs

Audit unstructured prose in scope, remove dead or stale text, move mechanically enforceable rules into code/tooling, and leave only crisp, high-signal survivors.

Scope defaults to the repository's agent-facing and root docs (`AGENTS.md`, `CLAUDE.md`, `README.md`, `docs/**`, `.agents/**`, `.claude/**`, `.cursor/**`), or to the files/directories the caller names.

## 1. Inventory and verify against reality

List every markdown/instruction file in scope and record each file's byte size (and total bytes) before edits. Read the actual codebase, package scripts, linter configs, and CI config, then classify each **claim** (not just whole files) into one of four buckets:

1. **Stale / contradicted:** Statements that no longer match the code, scripts, directory layout, or config.
2. **Restates code or tooling:** Prose describing types, signatures, file trees, package scripts, or rules an existing compiler/linter already enforces.
3. **Mechanically enforceable:** Rules an agent could violate that can instead be enforced by architecture, types, a lint rule, or a test.
4. **Irreducible judgment call / operational guardrail:** Repo-wide context, trade-offs, security/ops constraints, or product rules that code and tooling cannot enforce.

## 2. Enforce first, then delete

1. **Delete stale and redundant prose.** Remove everything in buckets 1 and 2 (or fix broken commands/facts only where a human genuinely needs them in `README.md`).
2. **Convert bucket 3 into executable checks.** Prefer the highest level that works:
   - Architecture / module encapsulation (hide internals so the wrong import fails)
   - Types (make the invalid state unrepresentable)
   - Lint or CI check (with an error message naming the right file, type, or function to use)
   - Behavioral test
   Prove each new check fails on a real violation, then **delete the replaced prose completely**—never leave duplicate prose beside the check.
3. **Protect real guardrails.** Never delete an operational, runtime, or security rule based on a guess. Keep it until real enforcing code exists and passes verification.

## 3. Tighten surviving prose

- Shrink always-on root files (`AGENTS.md`, `CLAUDE.md`) to concise, scannable bullets covering only bucket 4 survivors.
- Cut AI filler, hedging, throat-clearing, and duplicate explanations across files.
- Move subsystem-specific notes out of root `AGENTS.md` into subdirectory `AGENTS.md` files (or on-demand skills) so they don't bloat every session.

## 4. Report

Reply concisely with:
- **Byte delta:** Per-file and total bytes before vs. after.
- **Converted to code/tooling:** Each rule promoted to architecture, types, lints, or tests, plus the command proving it fails on a violation.
- **Deleted:** Summary of stale, redundant, or filler prose removed.
- **Survivors:** What stayed in root `AGENTS.md` / docs and why code or tooling can't enforce it.
