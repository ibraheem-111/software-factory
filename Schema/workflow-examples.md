# Workflow examples

End-to-end flows for the common vault operations. Commands are described in [command-reference.md](command-reference.md). Schema is in [frontmatter-schema.md](frontmatter-schema.md).

## 1. Ingest a new source

1. Create `Raw/Sources/<slug>.md` from `_templates/source-note.md`.
2. Fill `Title`, `Author`, `Reference`, `Created`, and `ContentType`. Leave `Processed: false`.
3. Run the `llm-wiki-ingest` skill — it extracts concepts and entities into `Wiki/` and ensures each new note cites the source.
4. `python3 scripts/wiki_tool.py source-scan --update --accept-covered` — refresh `Schema/source-manifest.jsonl` and flip `Processed: true` on the source now that it has coverage.
5. `python3 scripts/wiki_tool.py build` — refresh `Wiki/catalog.jsonl` and indexes.
6. `python3 scripts/wiki_tool.py lint && python3 scripts/wiki_tool.py source-lint` — must pass.
7. Commit.

## 2. Ask the wiki a question

1. Run the `llm-wiki-query` skill with the question.
2. The skill consults `Wiki/catalog.jsonl` (via `wiki_tool.py search-catalog --query "..."`) before opening any Raw context.
3. Open matching Wiki notes; only fall back to `Raw/Sources/` if Wiki is insufficient.
4. Cite each load-bearing claim with `[[wiki-slug]]`.

## 3. Connect a topic

1. Open `Wiki/Topics/<topic>.md`.
2. `python3 scripts/wiki_tool.py search-catalog --query "<topic>"` to find concepts/entities that belong under it.
3. Add the topic's wikilink to those notes' `topics` field.
4. `wiki_tool.py build && wiki_tool.py lint`, then commit.

## 4. Weekly maintenance

1. Run the `llm-wiki-maintain` skill.
2. It rebuilds `Wiki/catalog.jsonl`, then surfaces stale `seed` notes, broken `sources` references, and orphan notes.
3. Triage the report at `Wiki/Logs/<YYYY-MM-DD>-maintenance.md`.
4. Fix issues or open follow-up notes.
