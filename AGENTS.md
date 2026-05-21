# LLM Wiki Agent Guide

This vault follows the LLM wiki pattern: raw sources are preserved, wiki pages are synthesized and maintained, and every durable claim points back to source material.

## Directory Contract

- `Raw/articles/`: immutable source material such as web clips, transcripts, PDFs, and notes from external systems. Do not edit files under `Raw/`.
- `Wiki/`: agent-maintained pages using Obsidian `[[wikilinks]]`.
- `Schema/`: source of truth for page types, frontmatter, naming rules, and workflow examples.
- `_templates/`: page scaffolds to use when creating new wiki pages.
- `.agents/skills/`: repo-local operational instructions for ingest, query, and lint workflows.
- `scripts/`: maintenance scripts.
- `index.md`: catalog of wiki pages.
- `log.md`: audit trail of ingest and maintenance work.

See `Schema/workflow-examples.md` for concrete examples of ingest, query, lint, source coverage, and commit workflows.

## Non-Negotiables

- Never modify anything in `Raw/`.
- Use Obsidian-style `[[wikilinks]]`, not Markdown links, between wiki pages.
- Prefer updating an existing page over creating a duplicate.
- Use these filenames: `Concept - Name.md`, `Person - Full Name.md`, `Source - Title.md`.
- Every claim in a `Wiki/` page must cite at least one source path in `Raw/`.

## Rule 1: Ingest

When the user points you at a file in `Raw/`:

1. Read the source file without editing it.
2. Extract people, organizations, projects, sources, and concepts.
3. Search `Wiki/` for existing pages before creating new ones.
4. Update existing pages when they match the entity or concept.
5. Create missing pages from `_templates/` using the naming rules in `Schema/naming.md`.
6. Add `[[wikilinks]]` between related wiki pages.
7. Add or update source citations in frontmatter and body sections. Citations must be raw paths such as `Raw/articles/example.md`.
8. Update `index.md` with any created or changed wiki pages.
9. Append a dated entry to `log.md` with the source file and pages created or updated.

For an applied ingest checklist, see `Schema/workflow-examples.md`.

## Rule 2: Query

When the user asks a question:

1. Answer from `Wiki/` pages only.
2. Do not use `Raw/` as the answer source unless the user explicitly asks for ingestion or source inspection.
3. Cite the wiki pages used and mention their raw source citations when relevant.
4. If the wiki is silent or insufficient, say so and offer to ingest more source material.

For an applied query pattern, see `Schema/workflow-examples.md`.

## Rule 3: Lint

When the user says "lint":

1. Run `scripts/lint.sh`.
2. Fix reported broken `[[wikilinks]]`, missing frontmatter, and orphan wiki pages when the fix is clear.
3. Re-run the script after fixes.
4. Report what changed and what remains unresolved.

For lint and commit-gate examples, see `Schema/workflow-examples.md`.
