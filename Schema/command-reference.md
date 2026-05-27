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

## ingest_openai.py (optional — automated extraction)

`wiki_tool.py` does no extraction; the smart step (raw source → compiled notes) is normally done by the interactive agent. This script automates it with the OpenAI API instead.

It reads `OPENAI_API_KEY` from the environment (standard library only — no `pip install`), asks the model for notes supported by the source text, writes them under `Wiki/`, then runs `source-scan --update --accept-covered`, `build`, `lint`, `source-lint`, and `audit_public.py`.

```bash
export OPENAI_API_KEY=sk-...
python3 scripts/ingest_openai.py --list                  # show unprocessed sources
python3 scripts/ingest_openai.py                         # ingest all unprocessed
python3 scripts/ingest_openai.py --source Raw/Sources/foo.md --dry-run
python3 scripts/ingest_openai.py --model gpt-4o --commit
```

Flags: `--source` (one file, forces reprocess), `--model` (or `OPENAI_MODEL` env, default `gpt-4o`), `--temperature`, `--max-chars` (truncate body sent to the API), `--no-rename` (keep original source filenames), `--list`, `--dry-run`, `--commit`. A source is "unprocessed" when its `Processed` field is not `true`. AI-written notes are not committed unless `--commit` is passed — review them first.

By default the ingester **normalizes Raw source filenames** to kebab-case slugs (e.g. `Gromo Agro – El Agro…md` → `gromo-agro-el-agro….md`, capped at 80 chars) so the wikilinks citing them stay tidy. Pass `--no-rename` to disable.

### Shared environment & cron

`scripts/ingest_openai.py` is standard-library only, but to keep it off the system Python, all vaults share one virtual environment at `~/obsidian-vualts/.venv`.

```bash
bash scripts/setup_env.sh          # create ~/obsidian-vualts/.venv (no global installs)
cp ~/obsidian-vualts/.env.example ~/obsidian-vualts/.env   # then add your OPENAI_API_KEY
```

`scripts/ingest_cron.sh` is a cron wrapper: it loads `~/obsidian-vualts/.env`, runs the ingester for this vault through the shared venv, and commits if all checks pass. Schedule it with `crontab -e`, e.g. every 30 minutes (replace `<vault>` with the vault directory name; `$HOME` is expanded by cron's shell):

```cron
*/30 * * * * $HOME/obsidian-vualts/<vault>/scripts/ingest_cron.sh >> $HOME/obsidian-vualts/<vault>/.ingest-cron.log 2>&1
```

`.env` and `.ingest-cron.log` are gitignored; `.env` also lives outside every vault repo.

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
