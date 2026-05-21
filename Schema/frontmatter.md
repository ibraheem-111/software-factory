# Frontmatter Spec

All wiki pages must start with YAML frontmatter delimited by `---`.

## Common Fields

- `type`: one of `Concept`, `Person`, `Source`, or `Project`.
- `title`: human-readable title without the type prefix.
- `created`: ISO date, `YYYY-MM-DD`.
- `updated`: ISO date, `YYYY-MM-DD`.
- `sources`: list of paths under `Raw/` that support the page.
- `related`: list of `[[wikilinks]]` to related wiki pages.
- `status`: use `draft`, `active`, or `archived` when relevant.

## Concept

```yaml
---
type: Concept
title: Retrieval Augmented Generation
created: 2026-05-21
updated: 2026-05-21
sources:
  - Raw/articles/example.md
related:
  - "[[Source - Example Article]]"
status: draft
---
```

## Person

```yaml
---
type: Person
title: Full Name
created: 2026-05-21
updated: 2026-05-21
sources:
  - Raw/articles/example.md
related: []
aliases: []
---
```

## Source

```yaml
---
type: Source
title: Example Article
created: 2026-05-21
updated: 2026-05-21
source_path: Raw/articles/example.md
sources:
  - Raw/articles/example.md
related: []
---
```

## Project

```yaml
---
type: Project
title: Project Name
created: 2026-05-21
updated: 2026-05-21
sources:
  - Raw/articles/example.md
related: []
status: active
---
```

