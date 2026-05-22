# Frontmatter schema

Every Markdown note carries YAML frontmatter. There are two shapes:

- **Raw source notes** (under `Raw/Sources/`) — describe an external piece of source material.
- **Compiled Wiki notes** (under `Wiki/`) — distilled, reusable knowledge that cites one or more Raw sources.

The schema is enforced by `scripts/wiki_tool.py` (`lint` and `source-lint`). See [command-reference.md](command-reference.md) and [lint-checklist.md](lint-checklist.md).

## Raw source notes

| Field       | Type         | Required | Notes |
|-------------|--------------|----------|-------|
| Title       | string       | yes      | Human-readable title. May be empty in a fresh template. |
| Author      | string       | no       | |
| Reference   | string       | yes      | Canonical reference — URL, citation, or file path. |
| ContentType | list[string] | yes      | At least one of `markdown`, `pdf`, `html`, `audio`, `video`, `transcript`. |
| Created     | date         | yes      | ISO 8601 (`YYYY-MM-DD`). |
| Processed   | bool         | yes      | `true` once at least one Wiki note distills this source. |
| tags        | list[string] | yes      | Must include `source`. |

Example:

```yaml
---
Title: "Anthropic Prompt Caching Docs"
Author: "Anthropic"
Reference: "https://docs.anthropic.com/claude/docs/prompt-caching"
ContentType:
  - "markdown"
Created: 2026-05-21
Processed: false
tags:
  - "source"
---
```

## Compiled Wiki notes

| Field         | Type           | Required | Notes |
|---------------|----------------|----------|-------|
| tags          | list[string]   | yes      | Must contain **exactly one** type tag: `topic`, `concept`, `entity`, `project`, or `log`. Free-form tags may also appear. |
| topics        | list[wikilink] | yes      | Wiki-internal links to topic notes that group this note. May be empty. |
| status        | string         | yes      | Lifecycle state. Starts at `seed`. |
| created       | date           | yes      | ISO 8601. |
| updated       | date           | yes      | ISO 8601. |
| sources       | list[wikilink] | yes      | Each entry resolves to a file under `Raw/Sources/`. May be empty only on `seed` notes. |
| source_count  | int            | yes      | Must equal `len(sources)`. Enforced by `lint`. |
| aliases       | list[string]   | yes      | Alternative names. First entry, if present, becomes the catalog title. |

The type tag determines the directory:

| Type tag | Directory          |
|----------|--------------------|
| concept  | `Wiki/Concepts/`   |
| entity   | `Wiki/Entities/`   |
| topic    | `Wiki/Topics/`     |
| project  | `Wiki/Projects/`   |
| log      | `Wiki/Logs/`       |

Example (concept):

```yaml
---
tags:
  - "concept"
topics:
  - "[[llm-inference]]"
status: seed
created: 2026-05-21
updated: 2026-05-21
sources:
  - "[[anthropic-prompt-caching-docs]]"
source_count: 1
aliases:
  - "Prompt Caching"
---
```
