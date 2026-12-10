---
name: codebase-report
description: Analyze a repository (especially Python, GitLab CI, JSON configs, and IaC repos) using a deterministic `uv run` analyzer and synthesize a self-contained, offline interactive HTML architecture report for human understanding. Use when the user asks to understand a codebase, generate an HTML architecture report, map CI/cross-repo boundaries, or audit an AI-generated repo.
---

# Codebase Report

Generate a **single, self-contained, offline HTML report** designed for a human developer trying to understand a codebase (especially Python + GitLab CI + JSON config + IaC repos, or large AI-generated repos).

## Workflow

### Step 1: Run the deterministic analyzer first
Never guess the dependency graph, CI wiring, or dead code from memory. Run the bundled PEP 723 script via `uv run`:

```bash
uv run ~/.agents/skills/codebase-report/scripts/analyze.py <repo_root> --out /tmp/codebase-analysis.json
```

Read `/tmp/codebase-analysis.json` (or inspect its sections) to get ground truth on:
- File & LOC breakdown by directory/extension, and largest ("god") files
- Python AST module graph: internal imports, top hub modules, circular imports, community clusters, entrypoints, and `likely_orphaned_modules`
- GitLab CI pipelines & templates: stages, `spec.inputs`, `include:` (local + cross-repo `project:`/`component:`), `trigger:` (downstream repos), jobs/templates, and which Python/JSON/shell/Terraform files each job invokes
- JSON configs: top-level keys/structure, cross-references (`referenced_by`), and `likely_orphaned_configs`
- IaC & shell files (`.tf`, `.tfvars`, `.sh`, `Dockerfile`)

### Step 2: Targeted reading of high-leverage files
Using the JSON map, read **only the high-leverage files** needed to understand *why* things exist and *how* real flows work:
1. Root README / docs (if any) and `.gitlab-ci.yml` + key CI templates/components.
2. The top 5–10 hub/entrypoint Python files (highest `in_degree`, `out_degree`, or invoked by CI).
3. 2–5 representative JSON config files (and check how Python loads them—watch for dynamic loading like `glob`, `env` vars, or `importlib` before calling a file "dead").
4. Spot-check flagged `likely_orphaned_modules` and `likely_orphaned_configs` so your dead-code audit distinguishes **confirmed dead** vs. **dynamically loaded / externally called**.

### Step 3: Write a single self-contained offline HTML report
Write the report to `<repo_root>/codebase-report.html` (or the path the user requested).

#### Hard requirements for the HTML file
- **100% self-contained & offline:** Inline all CSS, JS, and SVG diagrams. **Zero external CDN links** (no Tailwind CDN, no Mermaid CDN, no Google Fonts) so it works on air-gapped/corporate networks and GitLab Pages.
- **No localhost server required:** Must open cleanly via `file://` in any browser.
- **Clean, scannable reader UX:**
  - Sticky left sidebar table of contents + dark/light mode toggle
  - Live client-side search/filter input across modules, CI jobs, and JSON configs
  - Collapsible detail cards so the page isn't an overwhelming wall of text
  - Crisp, intentional visual hierarchy (readable typography, restrained palette, color-coded badges for entrypoints, hubs, cross-repo boundaries, and warnings)

#### Required sections
1. **Executive Summary & Guided Reading Order**
   - Plain-English explanation of what this repo does, who calls it, and what it affects.
   - **"Start Here" reading list:** The 5–7 most important files in the order a human should open them to understand 80% of the repo.
   - Key stats strip (LOC, Python modules, CI jobs/templates, JSON configs, cross-repo touchpoints).
2. **Cross-Repo & CI Boundary Map** *(critical for IaC / shared-CI repos)*
   - Inline SVG architecture diagram showing: **Upstream Caller Repos → This Repo's CI Templates/Inputs → CI Jobs → Python Scripts & JSON Configs → Downstream Repos / Infrastructure**.
   - Table of exposed CI templates (`.job` templates, `spec: inputs:`, key CI variables) that other repos depend on, plus downstream `trigger:` / `include: project:` references.
3. **Module & Dependency Map**
   - Clean inline SVG (or interactive clickable filterable HTML/SVG) dependency graph grouped by logical domain/cluster—do **not** dump an unreadable hairball; cluster by subsystem and let the user click/filter by cluster or hub.
   - Searchable module table: file path, LOC, role summary, imports/imported-by counts, and entrypoints.
4. **End-to-End Execution Flows**
   - Trace 2–5 real flows from start to finish (e.g., *"Upstream repo triggers deploy pipeline → CI job X → `deploy.py` → loads `env/*.json` → runs Terraform / triggers downstream repo"*), each with an inline SVG flow diagram and concrete file/function references.
5. **JSON Configs & Data Contracts**
   - Inventory of JSON config files grouped by purpose/environment, showing top-level keys and **which CI jobs / Python scripts read them**.
6. **AI-Generated Repo Health & Cleanup Audit**
   - Call out concrete findings backed by the analyzer:
     - **Likely dead / orphaned Python modules & JSON configs** (noting any that might be dynamically loaded)
     - **Circular imports** and **god files / high fan-out hubs**
     - **Duplicated logic or inconsistent patterns** spotted during reading
     - Short prioritized cleanup checklist if the user wants to simplify the repo later.

### Step 4: Wrap up cleanly
- Tell the user the exact path to the generated HTML report (as a clickable file link) and summarize the top 3 takeaways.
- Remind them to add `codebase-report.html` to `.git/info/exclude` if they don't want to commit it to their private repo (or note it can be published directly to GitLab Pages).
