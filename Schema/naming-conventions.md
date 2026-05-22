# Naming conventions

## Files

- Lowercase, kebab-case: `prompt-caching.md`, `andrej-karpathy.md`.
- One note per file.
- Log entries use the ISO date as the slug: `Wiki/Logs/2026-05-21.md`.
- Generated files use fixed names — do not create human notes with these names:
  - `Wiki/index.md`, `Wiki/<Folder>/index.md`
  - `Wiki/catalog.jsonl`
  - `Wiki/log.md`
  - `Schema/source-manifest.jsonl`

## Slugs

- ASCII only.
- Words joined by hyphens.
- Singular form preferred unless the canonical name is plural.
- Once a slug is in use, treat it as stable — wikilinks across the vault depend on it. Rename via an alias and a follow-up sweep, not a silent move.

## Titles

The catalog renders the title in this order of precedence:

1. `aliases[0]` if present.
2. Frontmatter `Title` (source notes only).
3. First `# H1` in the body.
4. The slug, with hyphens replaced by spaces and words title-cased.

Style:
- Title Case for entities and concepts.
- Sentence case for topics, projects, and logs.

## Tags

- Compiled Wiki notes carry **exactly one** type tag — `topic`, `concept`, `entity`, `project`, or `log`.
- Raw source notes carry the `source` tag.
- Free-form tags may sit alongside the type tag: lowercase, hyphenated, no leading `#` inside the YAML list.

## Wikilinks

- Use the bare slug form: `[[prompt-caching]]`.
- Aliases via `[[slug|Display Text]]` only when grammar requires it.
- Do not link to paths (e.g. `[[Wiki/Concepts/...]]`).

## Directories

- `Wiki/<Type>/` is fixed: `Concepts`, `Entities`, `Topics`, `Projects`, `Logs`. Don't add new types without also updating `wiki_tool.py`.
- All raw material lives flat in `Raw/Sources/`. `ContentType` is a frontmatter field, not a sub-directory.
- Binary attachments go in `Raw/Files/` and are referenced by relative path from a source note.
