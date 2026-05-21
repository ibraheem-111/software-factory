# Workflow Examples

Adapted for this vault from the Wanderloots LLM Wiki core setup guide:
https://github.com/wanderloots-tutorials/vibe-coding/blob/main/wanderloots-llm-wiki-core-setup-v1.0.0.md

The source guide uses `Raw/Sources/` and a larger `wiki_tool.py` system. This vault uses `Raw/articles/`, top-level `index.md` and `log.md`, and `scripts/lint.sh`.

## Example: Ingest A New Source

Use this when a new clipped article, transcript, note, or PDF-derived Markdown file lands under `Raw/articles/`.

1. Confirm the source path is under `Raw/articles/`.
2. Search the existing wiki before creating anything new.

```bash
rg -n "topic|alias|person name" Wiki index.md
```

3. Open only the target source and the most relevant existing wiki pages.
4. Extract durable concepts, people, projects, and source metadata.
5. Update matching pages in `Wiki/` before creating new pages.
6. Create missing pages from `_templates/` and follow `Schema/naming.md`.
7. Add the raw source path to page frontmatter and cite the raw path near important claims.
8. Add `[[wikilinks]]` between related wiki pages.
9. Update `index.md`.
10. Append a dated entry to `log.md` listing the source and pages changed.
11. Run the lint gate.

```bash
scripts/lint.sh
```

Expected result:

- `Raw/articles/example.md` is unchanged.
- `Wiki/Concept - Example.md` contains cited claims and related `[[wikilinks]]`.
- `index.md` includes the created or updated pages.
- `log.md` records what source was ingested and what changed.

Bad result:

- A duplicate page is created when an existing page could have been updated.
- A wiki claim lacks a raw source path.
- The answer stays in `Raw/` instead of becoming a reusable `Wiki/` page.

## Example: Query The Wiki

Use this when the user asks what the wiki says about a topic.

1. Start with `index.md`.
2. Search compiled wiki pages.

```bash
rg -n "user topic|known alias" Wiki index.md
```

3. Open the most relevant `Wiki/` pages.
4. Answer from `Wiki/`, not from `Raw/`.
5. Mention raw source paths only when they already appear as citations in the wiki pages.
6. If the wiki is silent, say so and offer to ingest more source material.

Example response shape:

```text
The wiki currently says [answer]. This is based on `Wiki/Concept - Example.md`, which cites `Raw/articles/example.md`.
```

## Example: Lint And Repair

Use this when the user says "lint" or before committing a meaningful wiki change.

1. Run the lint script.

```bash
scripts/lint.sh
```

2. Fix clear findings:
   - broken `[[wikilinks]]`
   - missing required frontmatter on `Wiki/*.md`
   - wiki pages missing from `index.md`
3. Re-run the lint script.
4. Report any remaining findings that need user judgment.

Do not edit `Raw/` while repairing lint findings.

## Example: Find Unprocessed Sources

Use this when the user asks whether any clipped sources still need ingesting.

1. List source files.

```bash
find Raw/articles -type f ! -name '.gitkeep' -print
```

2. Check whether each source path appears in `log.md`.
3. For any missing source, inspect `Wiki/` and `index.md` to see whether it was ingested but not logged.
4. If it is truly unprocessed, ingest it using the ingest workflow above.

## Example: Commit Gate

Before committing wiki maintenance or ingest work:

1. Run `scripts/lint.sh`.
2. Check the worktree with `git status --short`.
3. Stage only the files that belong to the change.
4. Commit with a message that describes the vault change.

Do not include transient Obsidian workspace state, plugin caches, private files, or raw binary source files unless the user explicitly asks.
