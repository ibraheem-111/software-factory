#!/usr/bin/env python3
"""Ingest Raw sources into compiled Wiki notes using the OpenAI API.

The deterministic tooling (wiki_tool.py) handles cataloging and linting but does
no extraction. This script is the "brain": for each unprocessed source under
Raw/Sources/, it asks an OpenAI model to extract concepts/entities/topics that
are supported by the source text, writes the resulting notes under Wiki/
following the vault schema, then runs build + lint + source-lint.

Standard library only. Requires the OPENAI_API_KEY environment variable.

Examples:
  export OPENAI_API_KEY=sk-...
  python3 scripts/ingest_openai.py --list                 # show what would run
  python3 scripts/ingest_openai.py                        # ingest all unprocessed
  python3 scripts/ingest_openai.py --source Raw/Sources/foo.md --dry-run
  python3 scripts/ingest_openai.py --model gpt-4o --commit

Model is taken from --model, else OPENAI_MODEL, else the built-in default.
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import re
import subprocess
import sys
import unicodedata
import urllib.error
import urllib.request
from pathlib import Path

# Reuse the vault's deterministic helpers (same scripts/ dir).
SCRIPT_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(SCRIPT_DIR))
import wiki_tool  # noqa: E402

ROOT = wiki_tool.ROOT
RAW_SOURCES = wiki_tool.RAW_SOURCES
WIKI = wiki_tool.WIKI
ALLOWED_TAGS = wiki_tool.ALLOWED_TAGS

TAG_TO_FOLDER = {
    "topic": "Topics",
    "concept": "Concepts",
    "entity": "Entities",
    "project": "Projects",
    "log": "Logs",
}

OPENAI_URL = "https://api.openai.com/v1/chat/completions"
DEFAULT_MODEL = os.environ.get("OPENAI_MODEL", "gpt-4o")

SYSTEM_PROMPT = """\
You distill a single source document into reusable notes for an "LLM wiki" \
knowledge graph. The vault has three layers: Raw (immutable source material), \
Wiki (compiled reusable notes that cite sources), and Schema (the rules).

Your job: read ONE source and propose compiled Wiki notes extracted from it.

Hard rules:
- Only state facts explicitly supported by the source text. Never invent claims, \
URLs, quotes, dates, or attributions. If the source is thin, return few notes.
- Each note has exactly one type tag, one of: topic, concept, entity, project.
  - concept: an idea, term, method, or definition.
  - entity: a specific person, organization, product, or place.
  - topic: a higher-level subject that groups several concepts/entities.
- Slugs are lowercase kebab-case ASCII (e.g. "knowledge-graph").
- Bodies are concise (2-5 sentences) Markdown, no frontmatter, no headings \
required. You MAY link related notes from THIS batch using [[slug]] wikilinks.
- "topics" lists slugs of topic notes (from this batch) that the note belongs to.
- Prefer a small number of high-quality, clearly-sourced notes over many shallow \
ones. Create at most one topic note unless the source clearly spans several.

Respond with a JSON object of this exact shape:
{
  "notes": [
    {
      "tag": "concept",
      "slug": "knowledge-graph",
      "title": "Knowledge Graph",
      "aliases": ["Knowledge Graph"],
      "topics": ["llm-augmented-knowledge-management"],
      "body": "A structured representation of knowledge as nodes and relationships. ..."
    }
  ]
}
Return only the JSON object.
"""


def today() -> str:
    return dt.date.today().isoformat()


def slugify(text: str) -> str:
    # Transliterate accents to ASCII (e.g. "Gestión" -> "gestion") before slugging.
    text = unicodedata.normalize("NFKD", text or "")
    text = text.encode("ascii", "ignore").decode("ascii")
    text = text.strip().lower()
    text = re.sub(r"[^a-z0-9]+", "-", text)
    return text.strip("-")


def normalized_source_path(path: Path) -> Path:
    """Compute the clean kebab-case path a Raw source should live at.

    Does not touch disk. Caps length at a word boundary and avoids colliding
    with a different existing file by appending a numeric suffix.
    """
    slug = slugify(path.stem) or "source"
    if len(slug) > 80:
        slug = slug[:80].rsplit("-", 1)[0] or slug[:80]
    if slug == path.stem:
        return path
    target = path.with_name(f"{slug}.md")
    i = 2
    while target.exists() and target.resolve() != path.resolve():
        target = path.with_name(f"{slug}-{i}.md")
        i += 1
    return target


def _read(path: Path):
    return wiki_tool.parse_frontmatter(path.read_text(encoding="utf-8"))


def select_sources(args) -> list[Path]:
    if args.source:
        cand = Path(args.source)
        if not cand.is_absolute():
            cand = ROOT / args.source
        if not cand.exists():
            cand = RAW_SOURCES / Path(args.source).name
        if not cand.exists():
            raise SystemExit(f"source not found: {args.source}")
        return [cand]
    out = []
    for s in wiki_tool.walk_raw_sources():
        fm, _ = _read(s)
        processed = bool(fm.get("Processed", fm.get("processed", False)))
        if not processed:
            out.append(s)
    return out


# --- frontmatter emission ----------------------------------------------

_KNOWN_ORDER = ["tags", "topics", "status", "created", "updated",
                "sources", "source_count", "aliases"]
_SOURCE_ORDER = ["Title", "Author", "Reference", "ContentType", "Created", "Processed", "tags"]
_UNQUOTED_SCALARS = {"status", "created", "updated", "Created"}


def emit_frontmatter(fm: dict, order=None) -> str:
    order = order or _KNOWN_ORDER
    keys = [k for k in order if k in fm] + [k for k in fm if k not in order]
    lines = ["---"]
    for k in keys:
        v = fm[k]
        if isinstance(v, list):
            if not v:
                lines.append(f"{k}: []")
            else:
                lines.append(f"{k}:")
                for item in v:
                    lines.append(f'  - "{str(item).replace(chr(34), chr(39))}"')
        elif isinstance(v, bool):
            lines.append(f"{k}: {'true' if v else 'false'}")
        elif isinstance(v, int):
            lines.append(f"{k}: {v}")
        elif k in _UNQUOTED_SCALARS:
            lines.append(f"{k}: {v}")
        else:
            lines.append(f'{k}: "{str(v).replace(chr(34), chr(39))}"')
    lines.append("---")
    return "\n".join(lines) + "\n"


_WIKILINK_INNER = re.compile(r"\[\[([^\]|]+)(?:\|[^\]]*)?\]\]")
_YOUTUBE = re.compile(r"youtube\.com|youtu\.be", re.I)


def normalize_source_frontmatter(path: Path) -> bool:
    """Map common web-clipper frontmatter to the vault source schema, in place.

    Preserves the body. Web clippers emit lowercase `title`/`source`/`created`
    etc.; the vault requires `Title`, `Reference`, `ContentType`, `Created`,
    `Processed`, and a `tags` list containing `source`. Returns True if rewritten.
    """
    fm, body = wiki_tool.parse_frontmatter(path.read_text(encoding="utf-8"))
    if {"Title", "Reference", "Processed"} <= set(fm):
        return False  # already schema-compliant
    title = str(fm.get("Title") or fm.get("title") or path.stem)
    author = fm.get("Author") or fm.get("author") or ""
    if isinstance(author, list):
        author = author[0] if author else ""
    author = _WIKILINK_INNER.sub(r"\1", str(author)).strip()
    reference = str(fm.get("Reference") or fm.get("reference")
                    or fm.get("source") or fm.get("url") or "")
    created = str(fm.get("Created") or fm.get("created") or today())
    ct = fm.get("ContentType")
    if ct:
        content_type = ct if isinstance(ct, list) else [ct]
    else:
        tags_l = [str(t).lower() for t in (fm.get("tags") or [])]
        is_video = bool(_YOUTUBE.search(reference)) or "video" in tags_l or "videos" in tags_l
        content_type = ["video"] if is_video else ["html"]
    tags = [str(t) for t in (fm.get("tags") or []) if str(t).lower() != "videos"]
    if "source" not in tags:
        tags.append("source")
    new_fm = {
        "Title": title,
        "Author": author,
        "Reference": reference,
        "ContentType": content_type,
        "Created": created,
        "Processed": bool(fm.get("Processed", fm.get("processed", False))),
        "tags": tags,
    }
    sep = body if body.startswith("\n") else "\n" + body
    path.write_text(emit_frontmatter(new_fm, order=_SOURCE_ORDER) + sep, encoding="utf-8")
    return True


# --- OpenAI call --------------------------------------------------------

def call_openai(model: str, system: str, user: str, api_key: str, temperature: float) -> dict:
    payload = {
        "model": model,
        "messages": [
            {"role": "system", "content": system},
            {"role": "user", "content": user},
        ],
        "response_format": {"type": "json_object"},
        "temperature": temperature,
    }
    req = urllib.request.Request(
        OPENAI_URL,
        data=json.dumps(payload).encode("utf-8"),
        headers={"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=180) as resp:
            obj = json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        detail = e.read().decode("utf-8", "replace")
        raise SystemExit(f"OpenAI API error {e.code}: {detail}")
    except urllib.error.URLError as e:
        raise SystemExit(f"network error calling OpenAI: {e}")
    try:
        content = obj["choices"][0]["message"]["content"]
        return json.loads(content)
    except (KeyError, IndexError, json.JSONDecodeError) as e:
        raise SystemExit(f"unexpected OpenAI response: {e}\n{json.dumps(obj)[:800]}")


def build_user_prompt(title: str, reference: str, body: str, max_chars: int) -> str:
    truncated = body
    note = ""
    if max_chars and len(body) > max_chars:
        truncated = body[:max_chars]
        note = f"\n\n[... source truncated at {max_chars} chars ...]"
    return (
        f"Source title: {title}\n"
        f"Source reference: {reference or '(none)'}\n\n"
        f"Source content:\n{truncated}{note}"
    )


# --- note writing -------------------------------------------------------

def write_or_merge(note: dict, source_slug: str, day: str) -> tuple[str, str]:
    """Returns (action, repo_relative_path). action in {created, merged, skipped}."""
    tag = note.get("tag")
    if tag not in TAG_TO_FOLDER or tag not in ALLOWED_TAGS:
        return ("skipped", f"(invalid tag {tag!r})")
    folder = TAG_TO_FOLDER[tag]
    slug = slugify(note.get("slug") or note.get("title") or "")
    if not slug:
        return ("skipped", "(empty slug)")
    path = WIKI / folder / f"{slug}.md"
    link = f"[[{source_slug}]]"

    if path.exists():
        fm, body = wiki_tool.parse_frontmatter(path.read_text(encoding="utf-8"))
        sources = list(fm.get("sources") or [])
        if any(source_slug in str(s) for s in sources):
            return ("skipped", wiki_tool.relpath(path))
        sources.append(link)
        fm["sources"] = sources
        fm["source_count"] = len(sources)
        fm["updated"] = day
        path.write_text(emit_frontmatter(fm) + (body if body.startswith("\n") else "\n" + body),
                        encoding="utf-8")
        return ("merged", wiki_tool.relpath(path))

    topics = [slugify(t) for t in (note.get("topics") or []) if slugify(t)]
    aliases = note.get("aliases") or ([note["title"]] if note.get("title") else [])
    fm = {
        "tags": [tag],
        "topics": [f"[[{t}]]" for t in topics],
        "status": "seed",
        "created": day,
        "updated": day,
        "sources": [link],
        "source_count": 1,
        "aliases": [str(a) for a in aliases],
    }
    title = note.get("title") or slug.replace("-", " ").title()
    body = (note.get("body") or "").strip()
    text = emit_frontmatter(fm) + f"\n# {title}\n\n{body}\n"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    return ("created", wiki_tool.relpath(path))


# --- deterministic follow-up -------------------------------------------

def run_tool(*args: str) -> int:
    return subprocess.call([sys.executable, str(SCRIPT_DIR / "wiki_tool.py"), *args])


def run_audit() -> int:
    return subprocess.call([sys.executable, str(SCRIPT_DIR / "audit_public.py")])


# --- main ---------------------------------------------------------------

def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="ingest_openai")
    ap.add_argument("--source", help="ingest a single source (repo path or slug); forces reprocess")
    ap.add_argument("--model", default=DEFAULT_MODEL, help=f"OpenAI model (default {DEFAULT_MODEL})")
    ap.add_argument("--temperature", type=float, default=0.2)
    ap.add_argument("--max-chars", type=int, default=120000, help="truncate source body sent to the API")
    ap.add_argument("--no-rename", action="store_true",
                    help="do not normalize Raw source filenames to kebab-case slugs")
    ap.add_argument("--list", action="store_true", help="list sources that would be ingested, then exit")
    ap.add_argument("--dry-run", action="store_true", help="call the API and print the plan, but write nothing")
    ap.add_argument("--commit", action="store_true", help="git commit the result after a successful run")
    args = ap.parse_args(argv)

    sources = select_sources(args)
    if args.list:
        if not sources:
            print("no unprocessed sources")
        for s in sources:
            print(wiki_tool.relpath(s))
        return 0
    if not sources:
        print("no unprocessed sources; nothing to do")
        return 0

    api_key = os.environ.get("OPENAI_API_KEY")
    if not api_key:
        raise SystemExit("OPENAI_API_KEY is not set in the environment")

    day = today()
    totals = {"created": 0, "merged": 0, "skipped": 0}
    for src in sources:
        # Normalize the source filename to a clean slug so wikilinks citing it
        # stay tidy. Skip the rename on dry runs and when --no-rename is set.
        target = src if args.no_rename else normalized_source_path(src)
        if target != src and not args.dry_run:
            src.rename(target)
            print(f"renamed source: {src.name!r} -> {target.name}")
            src = target
        elif target != src:
            print(f"(dry-run) would rename source: {src.name!r} -> {target.name}")

        if not args.dry_run and normalize_source_frontmatter(src):
            print(f"normalized source frontmatter: {src.name}")

        fm, body = _read(src)
        title = str(fm.get("Title") or fm.get("title") or src.stem)
        reference = str(fm.get("Reference") or fm.get("reference") or "")
        source_slug = target.stem
        print(f"=== {wiki_tool.relpath(src)} -> OpenAI ({args.model}) ===")
        user = build_user_prompt(title, reference, body, args.max_chars)
        result = call_openai(args.model, SYSTEM_PROMPT, user, api_key, args.temperature)
        notes = result.get("notes") or []
        print(f"model proposed {len(notes)} note(s)")
        if args.dry_run:
            print(json.dumps(result, indent=2)[:4000])
            continue
        for n in notes:
            action, where = write_or_merge(n, source_slug, day)
            totals[action] = totals.get(action, 0) + 1
            print(f"  {action:8} {where}")

    if args.dry_run:
        print("\ndry-run: no files written")
        return 0

    print(f"\nnotes: {totals['created']} created, {totals['merged']} merged, {totals['skipped']} skipped")
    print("--- source-scan --update --accept-covered ---")
    run_tool("source-scan", "--update", "--accept-covered")
    print("--- build ---")
    run_tool("build")
    print("--- lint ---")
    rc_lint = run_tool("lint")
    print("--- source-lint ---")
    rc_slint = run_tool("source-lint")
    print("--- audit_public ---")
    rc_audit = run_audit()

    if rc_lint or rc_slint or rc_audit:
        print("\nchecks FAILED -- review before committing", file=sys.stderr)
        return 1

    if args.commit:
        subprocess.call(["git", "-C", str(ROOT), "add", "-A"])
        names = ", ".join(s.stem for s in sources)
        subprocess.call(["git", "-C", str(ROOT), "commit", "-m",
                         f"ingest via OpenAI: {names}"])
    return 0


if __name__ == "__main__":
    sys.exit(main())
