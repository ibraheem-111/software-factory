# Ingest Skill

Use this checklist when the user asks to ingest one or more files under `Raw/`.

## Checklist

1. Confirm every requested source path is under `Raw/`.
2. Read the source without editing it.
3. Extract candidate concepts, people, projects, and source metadata.
4. Search `Wiki/` for existing pages before creating new pages.
5. Create missing pages from `_templates/` and follow `Schema/naming.md`.
6. Add `[[wikilinks]]` between related wiki pages.
7. Put raw source paths in frontmatter `sources` and cite raw paths near important claims.
8. Update `index.md` with created or updated pages.
9. Append a dated entry to `log.md` with source paths and page changes.
10. Run `scripts/lint.sh` if the ingest created or renamed wiki pages.

## Good Behavior

- Update `Wiki/Concept - Retrieval Augmented Generation.md` when the concept already exists.
- Cite `Raw/articles/example.md` for claims taken from that source.
- Link related pages with `[[Concept - Retrieval Augmented Generation]]`.

## Bad Behavior

- Editing files under `Raw/`.
- Creating duplicate pages for the same concept.
- Answering from raw source text during a query instead of first ingesting it.

