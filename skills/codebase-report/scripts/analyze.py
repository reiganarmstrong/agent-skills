# /// script
# requires-python = ">=3.10"
# dependencies = [
#   "networkx>=3.2",
#   "pyyaml>=6.0",
# ]
# ///
"""Deterministic codebase analyzer for Python, GitLab CI, JSON configs, and IaC repos.

Outputs a structured JSON summary for an LLM agent to synthesize into a
self-contained human-readable HTML architecture report.
"""

from __future__ import annotations

import argparse
import ast
import json
import os
import re
import subprocess
import sys
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any

import networkx as nx
import yaml

IGNORE_DIRS = {
    ".git",
    ".hg",
    ".svn",
    ".venv",
    "venv",
    "env",
    ".tox",
    ".nox",
    "node_modules",
    "__pycache__",
    ".pytest_cache",
    ".mypy_cache",
    ".ruff_cache",
    ".terraform",
    ".terragrunt-cache",
    "dist",
    "build",
    "target",
    ".idea",
    ".vscode",
    ".ua",
    "htmlcov",
    ".next",
    ".nuxt",
    ".output",
    "playwright-report",
    "coverage",
}

IGNORE_FILES = {
    "package-lock.json",
    "yarn.lock",
    "pnpm-lock.yaml",
    "uv.lock",
    "poetry.lock",
    "Pipfile.lock",
    "Cargo.lock",
}

TEXT_EXTENSIONS = {
    ".py",
    ".yml",
    ".yaml",
    ".json",
    ".tf",
    ".tfvars",
    ".hcl",
    ".sh",
    ".bash",
    ".zsh",
    ".md",
    ".toml",
    ".ini",
    ".cfg",
    ".txt",
    ".sql",
    ".js",
    ".ts",
    ".tsx",
    ".jsx",
    ".go",
    ".rs",
    ".rb",
    ".dockerfile",
}

IAC_EXTENSIONS = {".tf", ".tfvars", ".hcl", ".bicep", ".tpl"}
SHELL_EXTENSIONS = {".sh", ".bash", ".zsh"}

ENTRYPOINT_DECORATORS = (
    "route",
    "get",
    "post",
    "put",
    "delete",
    "patch",
    "command",
    "group",
    "task",
    "shared_task",
    "entrypoint",
    "handler",
)


class GitLabSafeLoader(yaml.SafeLoader):
    """YAML SafeLoader that tolerates GitLab CI custom tags like !reference."""


def _gitlab_tag_constructor(loader: yaml.Loader, tag_suffix: str, node: yaml.Node) -> Any:
    if isinstance(node, yaml.SequenceNode):
        return {f"!{tag_suffix}": loader.construct_sequence(node)}
    if isinstance(node, yaml.MappingNode):
        return {f"!{tag_suffix}": loader.construct_mapping(node)}
    return {f"!{tag_suffix}": loader.construct_scalar(node)}


GitLabSafeLoader.add_multi_constructor("!", _gitlab_tag_constructor)


def should_skip_dir(name: str) -> bool:
    return name in IGNORE_DIRS or name.endswith(".egg-info")


def count_lines(text: str) -> int:
    if not text:
        return 0
    return text.count("\n") + (0 if text.endswith("\n") else 1)


def safe_read_text(path: Path, max_bytes: int = 2_000_000) -> str | None:
    try:
        if path.stat().st_size > max_bytes:
            return None
        return path.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return None


def collect_files(root: Path) -> list[Path]:
    """Use `git ls-files` when inside a git repo so all .gitignore rules are respected."""
    try:
        proc = subprocess.run(
            ["git", "-C", str(root), "ls-files", "--cached", "--others", "--exclude-standard", "-z"],
            capture_output=True,
            check=True,
            timeout=10,
        )
        files: list[Path] = []
        for raw in proc.stdout.split(b"\x00"):
            if not raw:
                continue
            rel = raw.decode("utf-8", errors="replace")
            parts = rel.split("/")
            if any(should_skip_dir(p) for p in parts[:-1]):
                continue
            if parts[-1] in IGNORE_FILES:
                continue
            full = root / rel
            if full.is_file():
                files.append(full)
        if files:
            return sorted(files)
    except Exception:
        pass

    files = []
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = sorted(d for d in dirnames if not should_skip_dir(d))
        for fname in sorted(filenames):
            if fname in IGNORE_FILES:
                continue
            files.append(Path(dirpath) / fname)
    return files


def rel_str(path: Path, root: Path) -> str:
    return path.relative_to(root).as_posix()


def module_name_from_path(rel_path: str) -> str:
    p = rel_path[:-3] if rel_path.endswith(".py") else rel_path
    parts = p.split("/")
    if parts and parts[-1] == "__init__":
        parts = parts[:-1]
    return ".".join(parts)


def build_python_module_index(py_files: list[str]) -> dict[str, str]:
    """Map dotted module names (including nested */src/ layouts) to relative file paths."""
    index: dict[str, str] = {}
    for rel in py_files:
        mod = module_name_from_path(rel)
        if mod:
            index[mod] = rel
        for prefix in ("src/", "lib/", "app/", "scripts/"):
            if rel.startswith(prefix):
                trimmed = module_name_from_path(rel[len(prefix) :])
                if trimmed and trimmed not in index:
                    index[trimmed] = rel
        if "/src/" in rel:
            after_src = rel.split("/src/", 1)[1]
            trimmed = module_name_from_path(after_src)
            if trimmed and trimmed not in index:
                index[trimmed] = rel
    return index


def resolve_python_import(
    importer_rel: str,
    target: str | None,
    level: int,
    names: list[str],
    mod_index: dict[str, str],
) -> list[str]:
    resolved: set[str] = set()
    importer_mod = module_name_from_path(importer_rel)
    importer_pkg_parts = importer_mod.split(".")
    if not importer_rel.endswith("__init__.py") and importer_pkg_parts:
        importer_pkg_parts = importer_pkg_parts[:-1]

    candidates: list[str] = []
    if level > 0:
        up = level - 1
        base_parts = importer_pkg_parts[: len(importer_pkg_parts) - up] if up <= len(importer_pkg_parts) else []
        base = ".".join(base_parts)
        if target:
            full = f"{base}.{target}" if base else target
            candidates.append(full)
            for name in names:
                candidates.append(f"{full}.{name}")
        else:
            for name in names:
                candidates.append(f"{base}.{name}" if base else name)
    elif target:
        candidates.append(target)
        for name in names:
            candidates.append(f"{target}.{name}")

    for cand in candidates:
        parts = cand.split(".")
        while parts:
            joined = ".".join(parts)
            if joined in mod_index:
                resolved.add(mod_index[joined])
                break
            parts.pop()

    resolved.discard(importer_rel)
    return sorted(resolved)


def get_decorator_name(node: ast.expr) -> str:
    if isinstance(node, ast.Call):
        return get_decorator_name(node.func)
    if isinstance(node, ast.Attribute):
        return node.attr
    if isinstance(node, ast.Name):
        return node.id
    return ""


def analyze_python_files(root: Path, py_files: list[str], texts: dict[str, str]) -> dict[str, Any]:
    mod_index = build_python_module_index(py_files)
    modules: dict[str, dict[str, Any]] = {}
    graph = nx.DiGraph()
    external_imports: Counter[str] = Counter()
    syntax_errors: list[dict[str, str]] = []

    for rel in py_files:
        graph.add_node(rel)
        text = texts.get(rel, "")
        loc = count_lines(text)
        info: dict[str, Any] = {
            "path": rel,
            "loc": loc,
            "classes": [],
            "functions": [],
            "internal_imports": [],
            "external_imports": [],
            "entrypoints": [],
            "is_test": (
                "/tests/" in f"/{rel}"
                or "/test/" in f"/{rel}"
                or Path(rel).name.startswith("test_")
                or Path(rel).name.endswith("_test.py")
            ),
            "docstring": "",
        }
        try:
            tree = ast.parse(text, filename=rel)
        except SyntaxError as exc:
            syntax_errors.append({"path": rel, "error": str(exc)})
            modules[rel] = info
            continue

        if Path(rel).name == "__main__.py":
            info["entrypoints"].append("python -m package (__main__.py)")

        doc = ast.get_docstring(tree)
        if doc:
            info["docstring"] = doc.strip().splitlines()[0][:160]

        internal_set: set[str] = set()
        external_set: set[str] = set()

        for node in tree.body:
            if isinstance(node, ast.ClassDef):
                info["classes"].append(node.name)
            elif isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                info["functions"].append(node.name)
                for dec in node.decorator_list:
                    dname = get_decorator_name(dec)
                    if dname in ENTRYPOINT_DECORATORS:
                        info["entrypoints"].append(f"@{dname}:{node.name}")
            elif isinstance(node, ast.If):
                test_src = ast.unparse(node.test) if hasattr(ast, "unparse") else ""
                if "__name__" in test_src and "__main__" in test_src:
                    info["entrypoints"].append("if __name__ == '__main__'")

        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                for alias in node.names:
                    hits = resolve_python_import(rel, alias.name, 0, [], mod_index)
                    if hits:
                        internal_set.update(hits)
                    else:
                        top = alias.name.split(".")[0]
                        external_set.add(top)
                        external_imports[top] += 1
            elif isinstance(node, ast.ImportFrom):
                names = [a.name for a in node.names if a.name != "*"]
                hits = resolve_python_import(rel, node.module, node.level, names, mod_index)
                if hits:
                    internal_set.update(hits)
                elif node.level == 0 and node.module:
                    top = node.module.split(".")[0]
                    external_set.add(top)
                    external_imports[top] += 1

        info["internal_imports"] = sorted(internal_set)
        info["external_imports"] = sorted(external_set)
        for dep in info["internal_imports"]:
            graph.add_edge(rel, dep)
        modules[rel] = info

    # Graph metrics (pure-Python networkx algorithms, no numpy/scipy required)
    centrality = nx.degree_centrality(graph) if len(graph) > 1 else {}
    hubs = sorted(
        [
            {
                "path": n,
                "in_degree": graph.in_degree(n),
                "out_degree": graph.out_degree(n),
                "loc": modules[n]["loc"],
                "centrality": round(centrality.get(n, 0.0), 4),
            }
            for n in graph.nodes
        ],
        key=lambda x: (x["in_degree"], x["out_degree"], x["loc"]),
        reverse=True,
    )

    cycles: list[list[str]] = []
    if len(graph) <= 500:
        for i, cyc in enumerate(nx.simple_cycles(graph)):
            if i >= 20:
                break
            cycles.append(cyc)

    communities: list[list[str]] = []
    undirected = graph.to_undirected()
    if undirected.number_of_edges() > 0:
        try:
            comms = nx.community.greedy_modularity_communities(undirected)
            communities = [sorted(list(c)) for c in comms if len(c) > 1]
        except Exception:
            communities = []

    edges = [{"source": u, "target": v} for u, v in sorted(graph.edges())]

    return {
        "module_count": len(modules),
        "total_loc": sum(m["loc"] for m in modules.values()),
        "modules": modules,
        "edges": edges,
        "top_hubs": hubs[:20],
        "cycles": cycles,
        "communities": communities[:15],
        "top_external_imports": external_imports.most_common(25),
        "syntax_errors": syntax_errors,
    }


def is_gitlab_ci_file(rel: str, text: str) -> bool:
    name = Path(rel).name
    if name in (".gitlab-ci.yml", ".gitlab-ci.yaml"):
        return True
    if not (name.endswith(".yml") or name.endswith(".yaml")):
        return False
    lower = rel.lower()
    if any(seg in lower for seg in (".gitlab/", "/ci/", "ci/", "templates/", "pipelines/")):
        return True
    if any(kw in text for kw in ("\nstages:", "\ninclude:", "\n  script:", "\n  trigger:", "\nspec:")):
        return True
    return False


def flatten_script_lines(val: Any) -> list[str]:
    lines: list[str] = []
    if isinstance(val, str):
        lines.append(val)
    elif isinstance(val, list):
        for item in val:
            lines.extend(flatten_script_lines(item))
    elif isinstance(val, dict):
        for v in val.values():
            lines.extend(flatten_script_lines(v))
    return lines


def analyze_gitlab_ci(
    ci_files: list[str],
    texts: dict[str, str],
    py_files: list[str],
    json_files: list[str],
    sh_files: list[str],
) -> dict[str, Any]:
    parsed_files: list[dict[str, Any]] = []
    cross_repo_refs: list[dict[str, Any]] = []
    ci_referenced_py: set[str] = set()
    ci_referenced_json: set[str] = set()
    ci_referenced_sh: set[str] = set()

    py_basenames = {Path(p).name: p for p in py_files}
    json_basenames = {Path(p).name: p for p in json_files}
    sh_basenames = {Path(p).name: p for p in sh_files}

    for rel in ci_files:
        text = texts.get(rel, "")
        docs: list[Any] = []
        parse_error = None
        try:
            docs = [d for d in yaml.load_all(text, Loader=GitLabSafeLoader) if isinstance(d, dict)]
        except Exception as exc:
            parse_error = str(exc)

        spec_inputs: dict[str, Any] = {}
        stages: list[str] = []
        includes: list[dict[str, Any]] = []
        variables: dict[str, Any] = {}
        jobs: list[dict[str, Any]] = []

        reserved_top_keys = {
            "stages",
            "include",
            "variables",
            "default",
            "workflow",
            "image",
            "services",
            "before_script",
            "after_script",
            "cache",
            "spec",
            "pages",
        }

        for doc in docs:
            if "spec" in doc and isinstance(doc["spec"], dict) and isinstance(doc["spec"].get("inputs"), dict):
                spec_inputs.update(doc["spec"]["inputs"])
            if isinstance(doc.get("stages"), list):
                stages.extend(str(s) for s in doc["stages"])
            if isinstance(doc.get("variables"), dict):
                for k, v in doc["variables"].items():
                    variables[str(k)] = v if isinstance(v, (str, int, float, bool)) else str(type(v).__name__)

            raw_inc = doc.get("include")
            inc_list = raw_inc if isinstance(raw_inc, list) else ([raw_inc] if raw_inc else [])
            for item in inc_list:
                if isinstance(item, str):
                    includes.append({"type": "local_or_remote", "value": item})
                elif isinstance(item, dict):
                    includes.append(item)
                    if "project" in item:
                        cross_repo_refs.append(
                            {
                                "source_file": rel,
                                "kind": "include_project",
                                "project": item.get("project"),
                                "ref": item.get("ref"),
                                "file": item.get("file"),
                            }
                        )
                    elif "component" in item:
                        cross_repo_refs.append(
                            {
                                "source_file": rel,
                                "kind": "include_component",
                                "component": item.get("component"),
                            }
                        )
                    elif "remote" in item:
                        cross_repo_refs.append(
                            {
                                "source_file": rel,
                                "kind": "include_remote",
                                "remote": item.get("remote"),
                            }
                        )

            for key, val in doc.items():
                if key in reserved_top_keys and key != "pages":
                    continue
                if not isinstance(val, dict):
                    continue
                script_lines = (
                    flatten_script_lines(val.get("before_script"))
                    + flatten_script_lines(val.get("script"))
                    + flatten_script_lines(val.get("after_script"))
                )
                script_blob = "\n".join(script_lines)

                invoked_py = [p for p in py_files if p in script_blob]
                for bname, full in py_basenames.items():
                    if re.search(rf"(?<![\w.-]){re.escape(bname)}(?![\w.-])", script_blob) and full not in invoked_py:
                        invoked_py.append(full)
                ci_referenced_py.update(invoked_py)

                invoked_json = [p for p in json_files if p in script_blob]
                for bname, full in json_basenames.items():
                    if re.search(rf"(?<![\w.-]){re.escape(bname)}(?![\w.-])", script_blob) and full not in invoked_json:
                        invoked_json.append(full)
                ci_referenced_json.update(invoked_json)

                invoked_sh = [p for p in sh_files if p in script_blob]
                for bname, full in sh_basenames.items():
                    if re.search(rf"(?<![\w.-]){re.escape(bname)}(?![\w.-])", script_blob) and full not in invoked_sh:
                        invoked_sh.append(full)
                ci_referenced_sh.update(invoked_sh)

                trigger = val.get("trigger")
                if isinstance(trigger, dict) and "project" in trigger:
                    cross_repo_refs.append(
                        {
                            "source_file": rel,
                            "job": key,
                            "kind": "trigger_project",
                            "project": trigger.get("project"),
                            "branch": trigger.get("branch"),
                            "strategy": trigger.get("strategy"),
                        }
                    )
                elif isinstance(trigger, str):
                    cross_repo_refs.append(
                        {
                            "source_file": rel,
                            "job": key,
                            "kind": "trigger_project",
                            "project": trigger,
                        }
                    )

                extends = val.get("extends")
                extends_list = extends if isinstance(extends, list) else ([extends] if isinstance(extends, str) else [])

                jobs.append(
                    {
                        "name": key,
                        "is_template": key.startswith("."),
                        "stage": val.get("stage"),
                        "extends": extends_list,
                        "has_trigger": trigger is not None,
                        "invoked_python": sorted(set(invoked_py)),
                        "referenced_json": sorted(set(invoked_json)),
                        "invoked_shell": sorted(set(invoked_sh)),
                        "uses_terraform": bool(re.search(r"\b(terraform|tofu|terragrunt)\b", script_blob)),
                    }
                )

        # Also scan raw text for git clone / GitLab API project triggers
        for match in re.finditer(r"(?:git\s+clone|projects/[\w%.-]+/trigger/pipeline)\S*", text):
            cross_repo_refs.append(
                {
                    "source_file": rel,
                    "kind": "script_external_repo_ref",
                    "snippet": match.group(0)[:140],
                }
            )

        parsed_files.append(
            {
                "path": rel,
                "loc": count_lines(text),
                "spec_inputs": list(spec_inputs.keys()),
                "stages": stages,
                "includes": includes,
                "top_level_variables": list(variables.keys()),
                "jobs": jobs,
                "parse_error": parse_error,
            }
        )

    return {
        "ci_files": parsed_files,
        "cross_repo_refs": cross_repo_refs,
        "ci_referenced_python": sorted(ci_referenced_py),
        "ci_referenced_json": sorted(ci_referenced_json),
        "ci_referenced_shell": sorted(ci_referenced_sh),
    }


def analyze_json_configs(
    json_files: list[str],
    texts: dict[str, str],
    searchable_texts: dict[str, str],
) -> dict[str, Any]:
    configs: list[dict[str, Any]] = []
    orphaned: list[str] = []

    for rel in json_files:
        text = texts.get(rel, "")
        loc = count_lines(text)
        bname = Path(rel).name
        stem = Path(rel).stem

        top_type = "invalid"
        top_keys: list[str] = []
        item_count: int | None = None
        parse_error = None

        try:
            data = json.loads(text)
            if isinstance(data, dict):
                top_type = "object"
                top_keys = list(data.keys())[:30]
            elif isinstance(data, list):
                top_type = "array"
                item_count = len(data)
                if data and isinstance(data[0], dict):
                    top_keys = list(data[0].keys())[:20]
            else:
                top_type = type(data).__name__
        except Exception as exc:
            parse_error = str(exc)

        referenced_by: list[str] = []
        pattern = re.compile(rf"(?<![\w.-])(?:{re.escape(rel)}|{re.escape(bname)})(?![\w.-])")
        for other_rel, other_text in searchable_texts.items():
            if other_rel == rel:
                continue
            if pattern.search(other_text):
                referenced_by.append(other_rel)

        entry = {
            "path": rel,
            "loc": loc,
            "top_type": top_type,
            "top_keys": top_keys,
            "item_count": item_count,
            "referenced_by": sorted(referenced_by),
            "parse_error": parse_error,
        }
        configs.append(entry)
        if not referenced_by and stem not in ("package", "tsconfig", "jsconfig"):
            orphaned.append(rel)

    return {
        "count": len(configs),
        "configs": configs,
        "likely_orphaned_configs": orphaned,
    }


def analyze_repo(root: Path) -> dict[str, Any]:
    all_files = collect_files(root)
    rel_files = [rel_str(p, root) for p in all_files]

    ext_counts: Counter[str] = Counter()
    ext_loc: Counter[str] = Counter()
    dir_loc: Counter[str] = Counter()
    file_sizes: list[dict[str, Any]] = []
    texts: dict[str, str] = {}

    for p, rel in zip(all_files, rel_files):
        ext = p.suffix.lower() or ("dockerfile" if p.name.lower().startswith("dockerfile") else "(no ext)")
        ext_counts[ext] += 1
        top_dir = rel.split("/")[0] if "/" in rel else "."
        if p.suffix.lower() in TEXT_EXTENSIONS or p.name.lower().startswith("dockerfile") or p.name.startswith(".gitlab-ci"):
            text = safe_read_text(p)
            if text is not None:
                texts[rel] = text
                loc = count_lines(text)
                ext_loc[ext] += loc
                dir_loc[top_dir] += loc
                file_sizes.append({"path": rel, "loc": loc, "ext": ext})

    py_files = [r for r in rel_files if r.endswith(".py") and r in texts]
    json_files = [r for r in rel_files if r.endswith(".json") and r in texts]
    sh_files = [r for r in rel_files if Path(r).suffix.lower() in SHELL_EXTENSIONS and r in texts]
    iac_files = [
        r
        for r in rel_files
        if (Path(r).suffix.lower() in IAC_EXTENSIONS or Path(r).name.lower().startswith("dockerfile")) and r in texts
    ]
    ci_files = [r for r in rel_files if r in texts and is_gitlab_ci_file(r, texts[r])]

    py_report = analyze_python_files(root, py_files, texts)
    ci_report = analyze_gitlab_ci(ci_files, texts, py_files, json_files, sh_files)

    # Also check shell scripts for python invocations
    sh_referenced_py: set[str] = set()
    py_basenames = {Path(p).name: p for p in py_files}
    for sh_rel in sh_files:
        sh_text = texts[sh_rel]
        for p in py_files:
            if p in sh_text:
                sh_referenced_py.add(p)
        for bname, full in py_basenames.items():
            if re.search(rf"(?<![\w.-]){re.escape(bname)}(?![\w.-])", sh_text):
                sh_referenced_py.add(full)

    json_report = analyze_json_configs(json_files, texts, texts)

    # Compute likely orphaned Python files (not imported, not entrypoint, not test, not invoked by CI or shell)
    imported_targets = {e["target"] for e in py_report["edges"]}
    invoked_from_outside = set(ci_report["ci_referenced_python"]) | sh_referenced_py
    likely_orphaned_py = sorted(
        rel
        for rel, info in py_report["modules"].items()
        if rel not in imported_targets
        and rel not in invoked_from_outside
        and not info["entrypoints"]
        and not info["is_test"]
        and Path(rel).name != "__init__.py"
    )
    py_report["likely_orphaned_modules"] = likely_orphaned_py

    largest_files = sorted(file_sizes, key=lambda x: x["loc"], reverse=True)[:25]

    return {
        "repo_root": str(root.resolve()),
        "summary": {
            "total_files": len(rel_files),
            "analyzed_text_files": len(texts),
            "total_loc": sum(ext_loc.values()),
            "by_extension": [
                {"ext": ext, "files": ext_counts[ext], "loc": ext_loc[ext]}
                for ext, _ in ext_loc.most_common(20)
            ],
            "by_top_dir": [{"dir": d, "loc": loc} for d, loc in dir_loc.most_common(25)],
            "largest_files": largest_files,
        },
        "python": py_report,
        "gitlab_ci": ci_report,
        "json_configs": json_report,
        "iac_and_shell": {
            "iac_files": [{"path": r, "loc": count_lines(texts[r])} for r in iac_files],
            "shell_files": [{"path": r, "loc": count_lines(texts[r])} for r in sh_files],
            "shell_referenced_python": sorted(sh_referenced_py),
        },
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Analyze a Python/GitLab CI/JSON/IaC repo into JSON.")
    parser.add_argument("repo", nargs="?", default=".", help="Path to repository root")
    parser.add_argument("--out", "-o", help="Write JSON output to file instead of stdout")
    args = parser.parse_args()

    root = Path(args.repo).resolve()
    if not root.is_dir():
        print(f"Error: {root} is not a directory", file=sys.stderr)
        sys.exit(1)

    report = analyze_repo(root)
    payload = json.dumps(report, indent=2)
    if args.out:
        out_path = Path(args.out)
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(payload, encoding="utf-8")
        print(f"Wrote analysis to {out_path} ({report['summary']['total_loc']} LOC across {report['summary']['total_files']} files)")
    else:
        print(payload)


if __name__ == "__main__":
    main()
