---
name: wordcraft
description: >-
  Interact with WordCraft documents using wordcraft-cli and its stdio MCP
  server (headless mode with automation roots, plus direct CLI subcommands).
  Use when the user asks to read, inspect, write, format, render, convert, or
  edit a WordCraft document.
---

# WordCraft CLI & MCP

Use `wordcraft-cli` and its stdio MCP server to read, inspect, edit, render, and convert WordCraft documents.

## Connection Modes

### 1. Headless MCP Mode (current supported mode)
`wordcraft-cli mcp` runs a headless session over stdio and **requires** both `--automation-read-root` and `--automation-write-root` (the same directory may be passed for both; symlinks are followed):

```bash
wordcraft-cli mcp \
  --automation-read-root <DIR> \
  --automation-write-root <DIR> \
  [--author "Author Name"]
```

All file reads (`open_document`, inserting text/images, templates) are confined to `--automation-read-root`, and all file writes (`save_document`, exports) are confined to `--automation-write-root`.

### 2. Live App Bridge (`--connect`) — Currently Disabled
In `wordcraft-cli 0.20.1+`, `wordcraft-cli mcp --connect HOST:PORT` is **refused** until the desktop app confines its control channel to automation roots (`storytold/wordcraft#3695`, `#5819`).
- Do **not** try `--connect` first or tell the user to launch WordCraft with `--control` to enable MCP.
- When the user asks to read or edit an **open** WordCraft document:
  1. Ask for (or locate) the saved file path on disk and use headless MCP (`--open <FILE>` or `--root <DIR>`).
  2. If the user needs unsaved in-memory content from the open GUI window, note that headless MCP only sees what is saved on disk (use `cua-driver` if GUI inspection is explicitly wanted).
  3. Be careful when saving over a file that is currently open in the WordCraft GUI—either confirm before overwriting or write to a new copy so unsaved GUI edits aren't lost or out of sync.

### 3. Direct CLI Subcommands (quick one-off tasks)
- `wordcraft-cli info <file>` — pages, words, paragraphs, properties (JSON)
- `wordcraft-cli text <file>` — plain text
- `wordcraft-cli inspect <file>` — document structure (JSON)
- `wordcraft-cli validate <file> [--json]` — structural integrity check
- `wordcraft-cli convert <in> <out>` — convert between `docx`, `doc` (read), `pdf`, `odt`, `rtf`, `html`, `md`, `tex`, `txt`, `json`, `png`, `xml`
- `wordcraft-cli render <file> <out.png> [--page N] [--scale S]` — render a page to PNG
- `wordcraft-cli run [--file F] [--script FILE|-] [--cmd 'id={json}' ...] [--save OUT ...]` — run commands headlessly and save
- `wordcraft-cli commands [--json]` — list all available command IDs

## Calling WordCraft MCP Tools

Use the bundled helper [mcp_call.py](./scripts/mcp_call.py) to run one or more MCP tool calls in a single headless session. Each invocation starts a fresh headless session, so pass `--open <FILE>` (or call `open_document` / `new_document` inside `--batch`) and remember to call `save_document` if you want edits written to disk.

```bash
# Read text from a saved document (auto-sets read/write root to the file's folder)
python3 ~/.agents/skills/wordcraft/scripts/mcp_call.py --open /path/to/doc.docx get_text

# Inspect structure of a saved document
python3 ~/.agents/skills/wordcraft/scripts/mcp_call.py --open /path/to/doc.docx inspect_document

# Create or edit and save in one headless MCP session (--batch)
python3 ~/.agents/skills/wordcraft/scripts/mcp_call.py --root /path/to/dir --batch <<'EOF'
[
  {"tool": "new_document", "args": {"template": "blank"}},
  {"tool": "execute", "args": {"command": "para.style", "params": {"style": "Heading 1"}}},
  {"tool": "type_text", "args": {"text": "Title"}},
  {"tool": "execute", "args": {"command": "text.newParagraph"}},
  {"tool": "execute", "args": {"command": "para.style", "params": {"style": "Normal"}}},
  {"tool": "type_text", "args": {"text": "Body text."}},
  {"tool": "save_document", "args": {"path": "/path/to/dir/out.docx"}}
]
EOF

# Separate read and write roots, with tracked-changes author
python3 ~/.agents/skills/wordcraft/scripts/mcp_call.py \
  --read-root /path/to/in --write-root /path/to/out --author "Reviewer" \
  --open /path/to/in/doc.docx inspect_document
```

Key helper flags:
- `--open FILE`: Opens `FILE` via `open_document` before running the requested tool(s); also sets the default read/write root to `FILE`'s directory if no root flags are given.
- `--root DIR`: Sets both `--automation-read-root` and `--automation-write-root` to `DIR` (defaults to `--open`'s directory, or current working directory).
- `--read-root DIR` / `--write-root DIR`: Set read and write automation roots independently.
- `--author NAME`: Sets `--author` for tracked changes and comments.
- `--connect HOST:PORT`: Opt-in live bridge flag (currently refused by `wordcraft-cli 0.20.1+`).

## Common MCP Tools

- **Documents:** `list_documents`, `new_document`, `open_document`, `save_document`
- **Reading & Inspection:** `inspect_document`, `get_text`, `render_page`, `parity`
- **Editing:** `type_text`, `select_text`, `insert_table`, `execute`, `batch`
- **Discovery:** `list_commands` (pass `{"query": "..."}` to find command IDs and parameters)
- **Desktop-only (unavailable in headless mode):** `screenshot`, `click`, `key`, `ui_inspect`

## Workflow Guidelines

1. **Inspect first:** Open the file and call `inspect_document` (or `get_text`) before editing so you know its current styles, blocks, and structure.
2. **Batch edits & save in the same session:** Because each `mcp_call.py` call is a fresh headless session, group open → edit → verify → `save_document` into a single `--batch` call.
3. **Use standard fonts:** WordCraft does not support all fonts. Stick to standard, widely supported fonts (e.g., Times New Roman, Arial, Helvetica, Georgia, Calibri, Courier New) unless the user explicitly asks for another.
4. **Verify:** Call `inspect_document` (or `render_page` for layout-sensitive changes) after editing to confirm the result.
5. **Avoid clobbering open GUI files:** If the document may be open in the WordCraft desktop app with unsaved changes, confirm before overwriting the original path or save to a separate output path.
