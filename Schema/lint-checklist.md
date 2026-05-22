# Lint checklist

`scripts/wiki_tool.py` enforces these. The checklist documents the rules; the tool is the source of truth. See [command-reference.md](command-reference.md).

## Compiled Wiki notes — `wiki_tool.py lint`

- [ ] `tags` contains exactly one type tag from `{topic, concept, entity, project, log}`.
- [ ] `source_count` is an integer.
- [ ] `source_count == len(sources)`.
- [ ] Each entry in `sources` resolves to an existing file under `Raw/Sources/`.

## Raw source notes — `wiki_tool.py source-lint`

- [ ] Frontmatter has `Title`, `Reference`, `Created`, `Processed`, and `tags`.
- [ ] `tags` includes `source`.
- [ ] If `Processed: true`, at least one Wiki note cites this source.

## Out-of-band checks

Not yet enforced by lint — track manually until they earn automation:

- [ ] Filename slug matches the wikilinks pointing at the note.
- [ ] `created` and `updated` are ISO 8601, `updated >= created`.
- [ ] Type tag matches the directory the note lives in.
- [ ] No factual claim without a citation.
- [ ] No fabricated URLs, authors, or quotes.
- [ ] No tracked plugin/cache state — caught by `scripts/audit_public.py`.
