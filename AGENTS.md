# AGENTS.md

Guidance for AI agents working in this vault.

## Rules

- Treat `Raw/Sources/` as source material, not as compiled notes.
- Write reusable knowledge only under `Wiki/`.
- Keep every compiled note linked to one or more Raw sources.
- Search `Wiki/catalog.jsonl` before opening broad Raw context.
- Run `build`, `lint`, and source checks before commits.
- Do not invent citations or create unsupported claims.

## Layout

- `Raw/Sources/` — source material (articles, papers, transcripts). Read-only inputs.
- `Raw/Files/` — binary attachments referenced by sources.
- `Wiki/` — compiled knowledge. Every note here cites at least one Raw source.
  - `Concepts/` — definitions, ideas, terminology.
  - `Entities/` — people, orgs, products, places.
  - `Topics/` — higher-level subject pages.
  - `Projects/` — active work and ongoing investigations.
  - `Logs/` — dated session notes.
- `Schema/` — frontmatter schema, naming, lint rules.
- `_templates/` — note templates.
- `scripts/` — build, lint, and maintenance scripts.

## Skills

- `llm-wiki-ingest` — convert a Raw source into compiled Wiki notes.
- `llm-wiki-query` — answer from the wiki; cite notes and sources.
- `llm-wiki-lint` — validate notes against schema and link integrity.
- `llm-wiki-maintain` — rebuild the catalog, surface orphans and broken links.

## Reference

- [Schema/frontmatter-schema.md](Schema/frontmatter-schema.md)
- [Schema/naming-conventions.md](Schema/naming-conventions.md)
- [Schema/lint-checklist.md](Schema/lint-checklist.md)
- [Schema/workflow-examples.md](Schema/workflow-examples.md)
- [Schema/command-reference.md](Schema/command-reference.md)
