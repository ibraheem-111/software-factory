---
name: llm-wiki-query
description: Answer a question from the wiki, with citations. Trigger when the user asks a question that should be answered from existing notes rather than reasoning from scratch.
---

# llm-wiki-query

Answer the user's question from compiled `Wiki/` notes, citing each load-bearing claim.

## Steps

1. Search `Wiki/catalog.jsonl` for candidate notes by `id`, `title`, and `tags`.
2. Open the top matches under `Wiki/`. Do **not** open `Raw/Sources/` first — the catalog and compiled notes exist precisely to avoid that.
3. If Wiki notes don't fully answer the question, open the Raw sources they cite (`sources:` field).
4. Compose the answer. Cite each load-bearing claim with `[[wiki-note-id]]`.
5. If something cannot be cited, say so explicitly. Suggest ingesting a source to close the gap.

## Constraints

- Wiki-first, Raw-second. Never start with broad Raw context.
- Never cite a note, URL, or author that does not exist in the vault or in a cited source.
- If the wiki has nothing relevant, say so. Do not improvise from training data and present it as wiki content.
