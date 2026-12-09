#!/usr/bin/env python3
"""Minimal stdio JSON-RPC client for `wordcraft-cli mcp`."""

import argparse
import json
import os
import subprocess
import sys


def main() -> int:
    parser = argparse.ArgumentParser(description="Call WordCraft MCP tools over stdio.")
    parser.add_argument(
        "--root",
        help="Directory for both --automation-read-root and --automation-write-root",
    )
    parser.add_argument(
        "--read-root",
        help="Directory for --automation-read-root (defaults to --root, --open's dir, or cwd)",
    )
    parser.add_argument(
        "--write-root",
        help="Directory for --automation-write-root (defaults to --root, --read-root, --open's dir, or cwd)",
    )
    parser.add_argument(
        "--author",
        help="Author name for tracked changes and comments (--author)",
    )
    parser.add_argument(
        "--open",
        dest="open_path",
        help="Open this document via open_document before running the requested tool(s)",
    )
    parser.add_argument(
        "--connect",
        help="WordCraft live control host:port (note: refused in wordcraft-cli 0.20.1+ until #3695/#5819)",
    )
    parser.add_argument(
        "--headless",
        action="store_true",
        help="Run in headless mode (default; kept for compatibility)",
    )
    parser.add_argument(
        "--batch",
        action="store_true",
        help='Read a JSON array of {"tool": ..., "args": ...} objects from stdin',
    )
    parser.add_argument("tool", nargs="?", help="MCP tool name (when not using --batch)")
    parser.add_argument("args_json", nargs="?", default="{}", help="JSON object of tool arguments")
    ns = parser.parse_args()

    if ns.batch:
        calls = json.load(sys.stdin)
    else:
        if not ns.tool:
            parser.error("Provide a tool name or --batch")
        calls = [{"tool": ns.tool, "args": json.loads(ns.args_json)}]

    open_abs = os.path.abspath(ns.open_path) if ns.open_path else None

    cmd = ["wordcraft-cli", "mcp"]
    if ns.connect and not ns.headless:
        cmd.extend(["--connect", ns.connect])
    else:
        fallback_root = os.path.dirname(open_abs) if open_abs else os.getcwd()
        read_root = ns.read_root or ns.root or ns.write_root or fallback_root
        write_root = ns.write_root or ns.root or ns.read_root or fallback_root
        cmd.extend(
            [
                "--automation-read-root",
                os.path.abspath(read_root),
                "--automation-write-root",
                os.path.abspath(write_root),
            ]
        )
        if ns.author:
            cmd.extend(["--author", ns.author])

    proc = subprocess.Popen(
        cmd,
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
    )
    assert proc.stdin and proc.stdout and proc.stderr

    req_id = 0

    def send(obj: dict) -> None:
        proc.stdin.write(json.dumps(obj) + "\n")
        proc.stdin.flush()

    def rpc(method: str, params: dict | None = None) -> dict:
        nonlocal req_id
        req_id += 1
        payload: dict = {"jsonrpc": "2.0", "id": req_id, "method": method}
        if params is not None:
            payload["params"] = params
        send(payload)
        line = proc.stdout.readline()
        if not line:
            err = proc.stderr.read()
            raise RuntimeError(f"wordcraft-cli mcp closed unexpectedly. stderr:\n{err}")
        return json.loads(line)

    try:
        rpc(
            "initialize",
            {
                "protocolVersion": "2024-11-05",
                "capabilities": {},
                "clientInfo": {"name": "wordcraft-skill", "version": "1.1"},
            },
        )
        send({"jsonrpc": "2.0", "method": "notifications/initialized"})

        if open_abs:
            open_res = rpc(
                "tools/call",
                {"name": "open_document", "arguments": {"path": open_abs}},
            )
            if "error" in open_res or open_res.get("result", {}).get("isError"):
                print(json.dumps(open_res, indent=2), file=sys.stderr)
                return 1

        results = []
        for item in calls:
            res = rpc(
                "tools/call",
                {"name": item["tool"], "arguments": item.get("args", {})},
            )
            results.append(res)

        out = results[0] if len(results) == 1 and not ns.batch else results
        print(json.dumps(out, indent=2))
        return 0
    finally:
        proc.stdin.close()
        proc.wait(timeout=5)


if __name__ == "__main__":
    raise SystemExit(main())
