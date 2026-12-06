---
name: lean-integration-tests
description: Reduce a bloated or brittle test suite to a small set of durable end-to-end integration tests that exercise the real public interface and verify persistent behavior. Use when the user asks to simplify, slim down, or convert tests to a few durable integration tests, or invokes $lean-integration-tests.
---

# Lean Integration Tests

Replace a verbose, granular, implementation-coupled test suite with a **few durable end-to-end integration tests** (typically 3–6 per feature/subsystem) that test the real functionality that actually persists across refactors.

## Philosophy

- **Test the public boundary, not the internals.** Call the real CLI, HTTP handler, or top-level entry point and let parsing, business logic, caching, persistence, and output generation run for real.
- **Fake only external boundaries.** Replace only network calls, third-party SDKs/APIs, or non-deterministic external systems. Never mock internal modules or helpers.
- **Optimize for durability across refactors.** A test should fail when a real user-facing capability breaks — not when an error message is reworded, a helper is renamed, a flag error changes, or HTML/UI markup is tweaked.
- **Prefer 3–6 rich integration workflows over 30 micro-tests.** Consolidate related behaviors into realistic multi-step flows (e.g., capture → first run builds cache → second run reuses cache).

## What to remove

Aggressively remove tests that are brittle or high-maintenance relative to their signal:

- Exact error-message substring checks (e.g., asserting specific phrasing in `ValueError`, `argparse`, or validation errors).
- Exhaustive CLI flag / malformed-input matrices (e.g., a parametrized test for every missing column or invalid flag combination).
- Exact markup, CSS class, whitespace, or formatting string checks in generated HTML/Markdown/logs.
- Private helper unit tests, internal JSON key equality checks, or mock call-order/call-count assertions on internal functions.
- Isolated unit tests whose behavior is already exercised realistically by an end-to-end integration test.
- Multiple separate tests per provider/option when one concise boundary test covers the contract.

## What to keep (or write)

Aim for a small set of high-signal integration tests covering the behaviors that actually persist:

1. **Primary end-to-end workflow + persistence/reuse:** Exercise the main happy path from realistic input fixtures to persisted output files, then run a second pass to verify cached/saved state is reused.
2. **Secondary modes & scoping options:** Combine key user-facing modes (e.g., batch/series execution, inline shortcuts, subset/filtering flags) into 1–2 realistic end-to-end flows.
3. **Failure recovery & resilience:** Verify that retries work on bad external responses and that partial failures degrade gracefully (e.g., continuing a batch and still writing output) without crashing.
4. **Safety & cost/permission guardrails:** Verify aborting confirmation prompts makes zero external calls, and hitting a budget/rate/safety limit stops cleanly.
5. **Thin adapter contract check (only when a shared external client/adapter was modified):** At most one compact test verifying the external request shape or unsupported-provider handling.

Keep assertions **high-level and behavioral**: exit codes, persisted files created/reused, key domain content present in output, and external boundary calls made (or avoided).

## Workflow

1. **Survey the current tests.**
   - List test files, line counts, and collected test cases (e.g., `pytest --collect-only -q` or the project's runner).
   - Check `git diff --stat` against the base branch if working on a feature branch, to see which test files are new vs. pre-existing (avoid touching unrelated pre-existing tests unless asked).
2. **Map the durable workflows.**
   - Read the public entry point(s) and identify the 3–6 persistent user workflows worth protecting.
3. **Write the lean integration test file(s).**
   - Build minimal, reusable boundary fakes (HTTP / SDK clients) and realistic fixtures.
   - Write the 3–6 end-to-end tests with durable behavioral assertions.
   - If a shared external client test file has bloated new unit tests, consolidate them into one concise contract test while preserving pre-existing tests.
4. **Delete the superseded granular tests.**
   - Remove the redundant test files or granular test functions.
5. **Verify.**
   - Run the full test suite and confirm every test passes cleanly and quickly.
   - Check `git diff --stat` to measure the reduction.
6. **Report concisely.**
   - Summarize what each remaining integration test covers, before/after test counts and line counts, and the test command result.
   - Do not commit or push unless the user asks.
