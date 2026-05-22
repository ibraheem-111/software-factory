---
name: llm-wiki-ingest
description: Ingest a Raw source into compiled Wiki notes. Trigger when the user asks to ingest, summarize, or extract knowledge from a file under Raw/Sources/.
---

# llm-wiki-ingest

Turn one `Raw/Sources/<slug>.md` into well-formed `Wiki/` notes.

## Steps

1. Read the source. If missing frontmatter, fill `kind`, `url`, `accessed`, `author` from the content. Use the source template in `_templates/` as a reference.
2. Identify candidates: concepts (definitions, terms), entities (people, orgs, products), and any topic anchors that group several of them.
3. For each candidate, check `Wiki/catalog.jsonl` first:
   - If a note already exists, append the source to its `sources:` list. Do not duplicate notes.
   - Otherwise create `Wiki/<Type>/<slug>.md` from the matching template.
4. Every new or touched Wiki note must include this source in `sources:` and follow [Schema/frontmatter-schema.md](../../../Schema/frontmatter-schema.md).
5. Run the `llm-wiki-lint` skill against the changed files.
6. Stage the changes and summarize what was created vs. updated. Do not commit unless asked.

## Constraints

- Do not write content that is not in the source. No invented claims, no fabricated quotes.
- If a wikilink target doesn't exist yet, create a stub note with `status: seed`.
- Keep notes small and atomic — one concept per file. Split when in doubt.
- Naming follows [Schema/naming-conventions.md](../../../Schema/naming-conventions.md).
