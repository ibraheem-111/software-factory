---
name: llm-wiki-lint
description: Validate notes against the schema, naming, and link rules. Trigger before commits or when the user asks to lint or check the vault.
---

# llm-wiki-lint

Enforce [Schema/lint-checklist.md](../../../Schema/lint-checklist.md) across the vault or a chosen subset.

## Steps

1. Determine scope:
   - Default: files changed since the last commit (`git diff --name-only` plus untracked Markdown).
   - Full vault if the user asks.
2. For each Markdown file:
   - Parse YAML frontmatter. Verify required fields against [Schema/frontmatter-schema.md](../../../Schema/frontmatter-schema.md).
   - Check the type tag in `tags` matches the directory the note lives in.
   - Check date fields are ISO 8601 and `updated >= created`.
   - Resolve every wikilink in the body and in `sources:` / `topics:` against the working tree.
3. Report findings grouped by file. One line per issue, prefixed with severity (`error` / `warn`).
4. Offer fixes for mechanical issues (date format, missing `updated`, type/dir mismatch). Do not rewrite prose.

## Constraints

- Read-only by default. Only mutate files when the user approves a specific fix.
- Surface the unresolved-wikilink count prominently — it is the most common source of rot.
- Exit non-zero (in scripted form) when any `error`-severity finding exists.
