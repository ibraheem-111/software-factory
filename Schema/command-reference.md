# Command reference

`scripts/wiki_tool.py` is the deterministic vault tool. Python standard library only — no third-party dependencies.

## Usage

```bash
python3 scripts/wiki_tool.py <command> [args]
```

## Commands

### doctor

Non-mutating health check.

```bash
python3 scripts/wiki_tool.py doctor
```

Reports:
- Python version (needs >= 3.9)
- Required folders exist
- Catalog and source-manifest presence (informational)
- Note counts per folder

### build

Regenerate the compiled-note catalog and folder indexes.

```bash
python3 scripts/wiki_tool.py build
```

Writes:
- `Wiki/catalog.jsonl` — one JSON object per compiled Wiki note
- `Wiki/index.md` — top-level index
- `Wiki/<Folder>/index.md` — per-folder index

### lint

Validate compiled Wiki notes.

```bash
python3 scripts/wiki_tool.py lint
```

Rules:
- exactly one tag from `{topic, concept, entity, project, log}`
- `source_count` equals `len(sources)`
- every entry in `sources` resolves to a file under `Raw/Sources/`

Exits non-zero on any failure.

### source-scan

List Raw sources and their coverage state.

```bash
python3 scripts/wiki_tool.py source-scan
python3 scripts/wiki_tool.py source-scan --update
python3 scripts/wiki_tool.py source-scan --update --accept-covered
```

Flags:
- `--update` — write `Schema/source-manifest.jsonl`
- `--accept-covered` — for each Raw source that is currently covered by a Wiki note, flip the source file's `Processed` field from `false` to `true`

### source-lint

Validate Raw source notes and coverage state.

```bash
python3 scripts/wiki_tool.py source-lint
```

Rules:
- each source has `Title`, `Reference`, `Created`, `Processed`, and `tags`
- `tags` includes `source`
- a source with `Processed: true` must have at least one covering Wiki note

### source-delta

Show Raw sources not represented in `Schema/source-manifest.jsonl` (and manifest entries with no underlying file).

```bash
python3 scripts/wiki_tool.py source-delta
```

### source-coverage

Show which Raw sources are covered by which compiled Wiki notes.

```bash
python3 scripts/wiki_tool.py source-coverage
```

### search-catalog

Substring search over `Wiki/catalog.jsonl`.

```bash
python3 scripts/wiki_tool.py search-catalog --query "prompt"
```

### log

Append a dated entry to `Wiki/log.md`.

```bash
python3 scripts/wiki_tool.py log --title "rebuilt catalog" --details "covered 12 new sources"
```

## Pre-commit hook

`scripts/install_hooks.sh` points git at `.githooks/`. The hook runs:

```bash
python3 scripts/wiki_tool.py build
python3 scripts/wiki_tool.py lint
python3 scripts/wiki_tool.py source-lint
python3 scripts/audit_public.py
```

Run once after cloning:

```bash
bash scripts/install_hooks.sh
```

## audit_public.py

Standalone safety scanner. Fails on obvious secrets, machine-local paths, private keys, and tracked plugin/cache state. Skips `.obsidian/`, `.agents/`, `_templates/`, and itself during content scanning.

```bash
python3 scripts/audit_public.py
```

## Catalog contract

`Wiki/catalog.jsonl` — one object per compiled Wiki note:

```json
{"path":"Wiki/Concepts/example.md","title":"Example","tag":"concept","topics":[],"sources":[],"updated":"YYYY-MM-DD"}
```

## Source manifest contract

`Schema/source-manifest.jsonl` — one object per Raw source:

```json
{"path":"Raw/Sources/example.md","title":"Example","processed":true,"covered_by":["Wiki/Concepts/example.md"],"updated":"YYYY-MM-DD"}
```
