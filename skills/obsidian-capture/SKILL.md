---
name: obsidian-capture
description: "Save notes, transcribed document photos, screenshots, or attachments into the local Obsidian vault (/home/reagan/obsidian-vault), which syncs live to CouchDB via Self-hosted LiveSync."
---

# Obsidian Capture

Use this skill when the user asks to save a note, transcribe a photo/screenshot of a document, or file something into Obsidian.

## Vault Location & Sync

- **Vault root:** `/home/reagan/obsidian-vault`
- **Base folder:** `/home/reagan/obsidian-vault/t3-code`
- **Default notes folder:** `/home/reagan/obsidian-vault/t3-code/notes` (unless the user specifies a folder or an existing folder in the vault is an obvious match)
- **Attachments folder:** `/home/reagan/obsidian-vault/t3-code/attachments`
- **Sync mechanism:** The `livesync-cli` Kubernetes Deployment in the `obsidian-livesync` namespace continuously syncs `/home/reagan/obsidian-vault` ↔ CouchDB (`http://couchdb:5984/obsidian`). Writing normal `.md` and image files to `/home/reagan/obsidian-vault` automatically pushes them to all Obsidian devices.

## Workflow

1. **Choose destination & filename**
   - Check existing folders in `/home/reagan/obsidian-vault` if the user mentions a category; otherwise default to `t3-code/notes/`.
   - Name the file `YYYY-MM-DD <Descriptive Title>.md` (using today's date, or the document's date when clearly present).
   - Strip characters invalid in filenames (`/ \ : * ? " < > |`).
   - Check whether the target file already exists before writing; never overwrite or delete an existing note without explicit confirmation.

2. **Transcribe & structure (for photos/screenshots of documents)**
   - Extract all readable text faithfully into clean Markdown (headings, bullet lists, Markdown tables for tabular data).
   - Preserve exact dates, numbers, names, URLs, and reference IDs.
   - Mark unclear text as `[illegible]` instead of guessing.
   - Add a brief 1–2 sentence summary at the top if the document is long.

3. **Include YAML frontmatter**
   ```yaml
   ---
   created: YYYY-MM-DD
   source: document-photo # or screenshot, note, web, etc.
   tags:
     - t3-code
   ---
   ```
   Add 1–3 relevant topic tags (lowercase, hyphenated).

4. **Attach the original image (when available as a file)**
   - If the user provided a local image path (or explicitly wants the image saved), copy it to `/home/reagan/obsidian-vault/t3-code/attachments/YYYY-MM-DD-<slug>.<ext>` and embed it at the bottom of the note under a `## Original` heading using Obsidian wikilink syntax:
     ```markdown
     ## Original

     ![[YYYY-MM-DD-<slug>.<ext>]]
     ```
   - If the image was pasted into chat without an accessible local file path, transcribe it to Markdown and mention if the original image file wasn't attached.

5. **Confirm**
   - Reply with a clickable link to the created note (and attachment, if saved).

## Guardrails

- Never modify or delete files under `.obsidian/` or anything outside `/home/reagan/obsidian-vault`.
- Never bulk-edit or delete existing notes unless the user explicitly asks.
- If the user reports notes aren't appearing in Obsidian, check the pod with:
  ```bash
  kubectl get pods -n obsidian-livesync
  kubectl logs -n obsidian-livesync deployment/livesync-cli --tail=30
  ```
