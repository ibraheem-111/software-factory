# Entity Types

Wiki pages use one of four page types. Prefer updating an existing page of the same type before creating a new page.

| Type | Filename | Purpose | Required frontmatter |
| --- | --- | --- | --- |
| Concept | `Concept - Name.md` | Explains an idea, method, pattern, term, or abstraction. | `type`, `title`, `created`, `updated`, `sources`, `related`, `status` |
| Person | `Person - Full Name.md` | Summarizes a person, their role, and notable relationships. | `type`, `title`, `created`, `updated`, `sources`, `related`, `aliases` |
| Source | `Source - Title.md` | Summarizes a raw source file and links to entities extracted from it. | `type`, `title`, `created`, `updated`, `source_path`, `sources`, `related` |
| Project | `Project - Name.md` | Tracks a project, initiative, product, or body of work. | `type`, `title`, `created`, `updated`, `sources`, `related`, `status` |

## Relationship Rules

- Use `related` for wiki pages that should be navigable from this page.
- Use `[[wikilinks]]` in body text when one wiki page explains, depends on, or gives context for another.
- Do not link to `Raw/` files with wikilinks. Cite raw paths as code spans, for example `Raw/articles/source.md`.

## Citation Rule

Every factual claim in a wiki page must be traceable to a path under `Raw/`. Put source paths in frontmatter and repeat the most relevant path near the claim when useful.

