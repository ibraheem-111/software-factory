---
name: llm-wiki-maintain
description: Periodic vault maintenance — rebuild the catalog, surface orphan notes, broken links, and stale drafts. Trigger weekly or after a batch of ingests.
---

# llm-wiki-maintain

Keep the vault navigable and accurate over time.

## Steps

1. Rebuild `Wiki/catalog.jsonl` via `python3 scripts/wiki_tool.py build`. One JSON object per compiled note with: `path`, `title`, `tag`, `topics`, `sources`, `updated`.
2. Identify and report:
   - **Orphans** — notes never referenced by another Wiki note's `topics` or by inline wikilinks in any body.
   - **Stale seeds** — `status: seed` with `updated` older than 30 days.
   - **Broken `sources:`** — entries that do not resolve to a file under `Raw/Sources/` (already caught by `wiki_tool.py lint`).
   - **Broken `topics:`** — entries that do not resolve to a file under `Wiki/`.
   - **Duplicate slugs** — same filename slug appearing in more than one folder under `Wiki/`.
3. Write the report to `Wiki/Logs/<YYYY-MM-DD>-maintenance.md` (type `log`).
4. Summarize counts back to the user. Offer to open the first few items for triage.

## Constraints

- This skill writes exactly two things: `Wiki/catalog.jsonl` and the dated maintenance log. Everything else is read-only.
- Do not delete or rewrite notes without explicit user approval.
- Run before any large refactor — the report is the input to that refactor.
