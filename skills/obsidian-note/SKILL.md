---
name: obsidian-note
description: "Create or update general-purpose Markdown notes in the local Obsidian vault (/home/reagan/obsidian-vault) for thoughts, ideas, lists, reference notes, summaries, or anything the user wants to jot down. Syncs automatically to CouchDB via Self-hosted LiveSync. (Use obsidian-capture instead for transcribing document photos, screenshots, or saving image attachments.)"
---

# Obsidian Note

Use this skill when the user wants to jot down a note, save an idea, write a reference/how-to note, create a list, summarize a conversation, or add to an existing note in Obsidian.

## Vault Location & Sync

- **Vault root:** `/home/reagan/obsidian-vault`
- **Default folder for uncategorized notes:** `/home/reagan/obsidian-vault/t3-code/notes`
- **Sync mechanism:** The `livesync-cli` Kubernetes Deployment in the `obsidian-livesync` namespace continuously syncs `/home/reagan/obsidian-vault` ↔ CouchDB (`http://couchdb:5984/obsidian`). Writing normal `.md` files under `/home/reagan/obsidian-vault` automatically pushes them to all Obsidian devices.

## Workflow

1. **Choose destination & filename**
   - List existing folders in `/home/reagan/obsidian-vault` (excluding hidden directories like `.obsidian`) to see if an existing folder is an obvious fit (e.g., `Health/`, `Gaming/`).
   - If the user specifies a folder or path, use it (creating the folder if they explicitly asked for a new one). Otherwise, file into a matching existing folder or fall back to `t3-code/notes/`.
   - Name the file `<Descriptive Title>.md` (clean title case, e.g. `Home Server Backup Plan.md`). Only prepend `YYYY-MM-DD ` when the note is date-specific (meeting notes, daily logs, journal entries) or the user requests it.
   - Strip characters invalid in filenames (`/ \ : * ? " < > |`).
   - Check if the target file already exists before writing:
     - If the user explicitly wants to add to an existing note, read it first and append/update in a style consistent with the file.
     - Never overwrite or delete an existing note without explicit confirmation.

2. **Draft the note**
   - Match the user's intent and length: keep quick thoughts concise instead of padding them out; organize longer brain-dumps or summaries with clear headings, bullet lists, checklists (`- [ ]`), tables, or fenced code blocks as appropriate.
   - Preserve exact details the user gave (names, numbers, commands, URLs, quotes).
   - Use Obsidian `[[wikilinks]]` only when referencing notes you verified exist in the vault.
   - Include lightweight YAML frontmatter on new notes unless the user asks for plain Markdown:
     ```yaml
     ---
     created: YYYY-MM-DD
     tags:
       - topic-tag
     ---
     ```
     Use 1–3 relevant, lowercase, hyphenated tags. Skip frontmatter when appending to an existing note that does not use it.

3. **Confirm**
   - Reply with a clickable link to the created or updated note and briefly confirm its folder/path.

## Guardrails

- Never modify or delete files under `.obsidian/` or anything outside `/home/reagan/obsidian-vault`.
- Never bulk-edit or delete existing notes unless the user explicitly asks.
- Match the **exact casing** of existing folders in Obsidian. LiveSync uses case-insensitive document IDs, so a mismatch between Linux (`Ocarina Of Time`) and a mobile/desktop device (`Ocarina of Time`) can block updates and spawn conflict branches or `... 1.md` duplicates.
- Avoid renaming synced folders casually; if you must rename one, verify `livesync-cli` state and winning revisions afterward.
- If the user reports notes aren't appearing in Obsidian, check the sync pod with:
  ```bash
  kubectl get pods -n obsidian-livesync
  kubectl logs -n obsidian-livesync deployment/livesync-cli --tail=30
  ```
  If the logs contain `Refusing to apply a filename case change across differently cased parent directories`, the Linux folder casing differs from Obsidian and needs to be aligned.
