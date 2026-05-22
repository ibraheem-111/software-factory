#!/usr/bin/env python3
"""Deterministic vault tooling. Python standard library only.

Commands:
  doctor          non-mutating health check
  build           generate Wiki/catalog.jsonl + index files
  lint            validate compiled Wiki notes
  source-scan     list Raw sources; --update writes Schema/source-manifest.jsonl
  source-lint     validate Raw source notes and coverage state
  source-delta    show Raw sources missing from the manifest
  source-coverage show which Raw sources are covered by which Wiki notes
  search-catalog  substring search over Wiki/catalog.jsonl
  log             append an entry to Wiki/log.md
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import re
import sys
from pathlib import Path
from typing import Optional

# --- paths --------------------------------------------------------------

ROOT = Path(__file__).resolve().parent.parent
WIKI = ROOT / "Wiki"
RAW = ROOT / "Raw"
RAW_SOURCES = RAW / "Sources"
RAW_FILES = RAW / "Files"
SCHEMA = ROOT / "Schema"
TEMPLATES = ROOT / "_templates"
SCRIPTS = ROOT / "scripts"

CATALOG = WIKI / "catalog.jsonl"
INDEX = WIKI / "index.md"
LOG = WIKI / "log.md"
SOURCE_MANIFEST = SCHEMA / "source-manifest.jsonl"

WIKI_FOLDERS = ["Concepts", "Entities", "Topics", "Projects", "Logs"]
ALLOWED_TAGS = {"topic", "concept", "entity", "project", "log"}
REQUIRED_FOLDERS = [
    WIKI, RAW, RAW_SOURCES, RAW_FILES, SCHEMA, TEMPLATES, SCRIPTS,
] + [WIKI / d for d in WIKI_FOLDERS]
MIN_PYTHON = (3, 9)
GENERATED_NAMES = {"index.md", "catalog.jsonl", "log.md", "source-manifest.jsonl"}


# --- helpers ------------------------------------------------------------

def relpath(p: Path) -> str:
    try:
        return p.relative_to(ROOT).as_posix()
    except ValueError:
        return str(p)


def is_generated(p: Path) -> bool:
    return p.name in GENERATED_NAMES


# --- frontmatter parser (stdlib only) -----------------------------------

def parse_frontmatter(text: str) -> tuple[dict, str]:
    """Parse YAML frontmatter. Returns (data, body)."""
    lines = text.splitlines()
    if not lines or lines[0].strip() != "---":
        return {}, text
    end = None
    for i in range(1, len(lines)):
        if lines[i].strip() == "---":
            end = i
            break
    if end is None:
        return {}, text
    fm = _parse_yaml(lines[1:end])
    body = "\n".join(lines[end + 1:])
    return fm, body


def _parse_yaml(lines: list[str]) -> dict:
    data: dict = {}
    current_key: Optional[str] = None
    for raw in lines:
        if not raw.strip():
            continue
        stripped = raw.lstrip()
        if stripped.startswith("- ") or stripped == "-":
            if current_key is not None and isinstance(data.get(current_key), list):
                value = stripped[1:].lstrip()
                data[current_key].append(_parse_scalar(value))
            continue
        if ":" not in raw:
            continue
        key, _, value = raw.partition(":")
        key = key.strip()
        value = value.strip()
        if value == "":
            data[key] = []
            current_key = key
        elif value.startswith("[") and value.endswith("]"):
            inner = value[1:-1].strip()
            data[key] = [_parse_scalar(x) for x in _split_inline(inner)] if inner else []
            current_key = None
        else:
            data[key] = _parse_scalar(value)
            current_key = None
    return data


def _split_inline(s: str) -> list[str]:
    out: list[str] = []
    buf: list[str] = []
    quote: Optional[str] = None
    for ch in s:
        if quote:
            buf.append(ch)
            if ch == quote:
                quote = None
            continue
        if ch in "\"'":
            quote = ch
            buf.append(ch)
            continue
        if ch == ",":
            out.append("".join(buf).strip())
            buf = []
            continue
        buf.append(ch)
    tail = "".join(buf).strip()
    if tail:
        out.append(tail)
    return out


def _parse_scalar(s: str):
    s = s.strip()
    if not s:
        return ""
    if len(s) >= 2 and s[0] == s[-1] and s[0] in "\"'":
        return s[1:-1]
    low = s.lower()
    if low == "true":
        return True
    if low == "false":
        return False
    if low in ("null", "none", "~"):
        return None
    if re.fullmatch(r"-?\d+", s):
        return int(s)
    return s


# --- source resolution --------------------------------------------------

_WIKILINK = re.compile(r"\[\[([^\]|]+)(?:\|[^\]]*)?\]\]")


def resolve_source_ref(ref: str) -> Path:
    """Resolve a source reference (wikilink, repo-relative path, or slug)
    to an absolute Path under Raw/Sources/."""
    ref = (ref or "").strip()
    if not ref:
        return RAW_SOURCES / ""
    m = _WIKILINK.search(ref)
    if m:
        ref = m.group(1).strip()
    if "/" in ref:
        if ref.startswith("Raw/") or ref.startswith("/"):
            p = ROOT / ref.lstrip("/")
        else:
            p = RAW_SOURCES / Path(ref).name
        if not str(p).endswith(".md"):
            p = p.with_suffix(".md")
        return p
    if ref.endswith(".md"):
        ref = ref[:-3]
    return RAW_SOURCES / f"{ref}.md"


# --- walks --------------------------------------------------------------

def walk_wiki_notes() -> list[Path]:
    out: list[Path] = []
    for folder in WIKI_FOLDERS:
        d = WIKI / folder
        if not d.is_dir():
            continue
        for p in sorted(d.rglob("*.md")):
            if is_generated(p):
                continue
            out.append(p)
    return out


def walk_raw_sources() -> list[Path]:
    if not RAW_SOURCES.is_dir():
        return []
    return sorted(p for p in RAW_SOURCES.rglob("*.md") if not is_generated(p))


# --- title extraction ---------------------------------------------------

def extract_title(body: str, fallback_slug: str, fm: dict) -> str:
    aliases = fm.get("aliases") or []
    if isinstance(aliases, list) and aliases:
        first = str(aliases[0]).strip()
        if first:
            return first
    title_field = fm.get("Title") or fm.get("title")
    if isinstance(title_field, str) and title_field.strip():
        return title_field.strip()
    for line in body.splitlines():
        m = re.match(r"^#\s+(.+?)\s*$", line)
        if m:
            return m.group(1).strip()
    return " ".join(w.capitalize() for w in fallback_slug.split("-"))


# --- IO helpers ---------------------------------------------------------

def _read(path: Path) -> tuple[dict, str]:
    try:
        text = path.read_text(encoding="utf-8")
    except OSError:
        return {}, ""
    return parse_frontmatter(text)


# --- records ------------------------------------------------------------

def _note_record(path: Path) -> dict:
    fm, body = _read(path)
    tags = fm.get("tags") or []
    type_tag = next((t for t in tags if t in ALLOWED_TAGS), "")
    topics = list(fm.get("topics") or [])
    sources = fm.get("sources") or []
    updated = fm.get("updated") or fm.get("created") or ""
    title = extract_title(body, path.stem, fm)
    norm_sources = [relpath(resolve_source_ref(s)) for s in sources]
    return {
        "path": relpath(path),
        "title": title,
        "tag": type_tag,
        "topics": topics,
        "sources": norm_sources,
        "updated": str(updated),
    }


def _source_record(path: Path, coverage: dict[str, list[str]]) -> dict:
    fm, body = _read(path)
    title = fm.get("Title") or fm.get("title") or extract_title(body, path.stem, fm)
    processed = bool(fm.get("Processed", fm.get("processed", False)))
    cov = sorted(coverage.get(relpath(path), []))
    updated = (
        fm.get("Updated") or fm.get("updated")
        or fm.get("Created") or fm.get("created") or ""
    )
    return {
        "path": relpath(path),
        "title": str(title),
        "processed": processed,
        "covered_by": cov,
        "updated": str(updated),
    }


def compute_coverage() -> dict[str, list[str]]:
    """source repo-path -> list of Wiki note repo-paths citing it."""
    coverage: dict[str, list[str]] = {}
    for n in walk_wiki_notes():
        fm, _ = _read(n)
        for ref in (fm.get("sources") or []):
            target = resolve_source_ref(ref)
            coverage.setdefault(relpath(target), []).append(relpath(n))
    return coverage


# --- commands -----------------------------------------------------------

def cmd_doctor(_args) -> int:
    issues = 0
    print("=== doctor ===")
    py = sys.version_info
    py_ok = (py.major, py.minor) >= MIN_PYTHON
    print(f"python: {py.major}.{py.minor}.{py.micro}  {'ok' if py_ok else 'WARN (need >= %d.%d)' % MIN_PYTHON}")
    if not py_ok:
        issues += 1
    print()
    print("folders:")
    for p in REQUIRED_FOLDERS:
        ok = p.is_dir()
        print(f"  {'ok     ' if ok else 'MISSING'} {relpath(p)}")
        if not ok:
            issues += 1
    print()
    print("artifacts:")
    for p in [CATALOG, SOURCE_MANIFEST]:
        print(f"  {'present     ' if p.exists() else 'not generated'} {relpath(p)}")
    print()
    print("counts:")
    for folder in WIKI_FOLDERS:
        d = WIKI / folder
        n = len([p for p in d.glob("*.md") if not is_generated(p)]) if d.is_dir() else 0
        print(f"  Wiki/{folder:<10} {n:5d}")
    print(f"  Raw/Sources       {len(walk_raw_sources()):5d}")
    print()
    print("ok" if issues == 0 else f"issues: {issues}")
    return 0 if issues == 0 else 1


def cmd_build(_args) -> int:
    notes = walk_wiki_notes()
    records: list[dict] = []
    by_folder: dict[str, list[dict]] = {f: [] for f in WIKI_FOLDERS}
    for n in notes:
        rec = _note_record(n)
        records.append(rec)
        folder = n.relative_to(WIKI).parts[0]
        if folder in by_folder:
            by_folder[folder].append(rec)
    CATALOG.parent.mkdir(parents=True, exist_ok=True)
    with CATALOG.open("w", encoding="utf-8") as f:
        for rec in records:
            f.write(json.dumps(rec, sort_keys=True) + "\n")
    # Top-level index
    lines = [
        "# Wiki",
        "",
        "_generated by `wiki_tool.py build` -- do not edit by hand._",
        "",
    ]
    for folder in WIKI_FOLDERS:
        items = sorted(by_folder.get(folder, []), key=lambda r: r["title"].lower())
        lines += [f"## {folder} ({len(items)})", ""]
        if not items:
            lines += ["_none yet._", ""]
            continue
        for rec in items:
            lines.append(f"- [[{Path(rec['path']).stem}|{rec['title']}]]")
        lines.append("")
    INDEX.write_text("\n".join(lines) + "\n", encoding="utf-8")
    # Per-folder indexes
    for folder in WIKI_FOLDERS:
        items = sorted(by_folder.get(folder, []), key=lambda r: r["title"].lower())
        flines = [
            f"# {folder}",
            "",
            "_generated by `wiki_tool.py build` -- do not edit by hand._",
            "",
        ]
        if not items:
            flines.append("_none yet._")
        else:
            for rec in items:
                flines.append(f"- [[{Path(rec['path']).stem}|{rec['title']}]]")
        (WIKI / folder / "index.md").write_text("\n".join(flines) + "\n", encoding="utf-8")
    print(f"build: {len(records)} catalog entries, top index, {len(WIKI_FOLDERS)} folder indexes")
    return 0


def cmd_lint(_args) -> int:
    failures = 0
    for n in walk_wiki_notes():
        fm, _ = _read(n)
        tags = fm.get("tags") or []
        type_tags = [t for t in tags if t in ALLOWED_TAGS]
        if len(type_tags) != 1:
            print(f"ERROR {relpath(n)}: must have exactly one tag from {sorted(ALLOWED_TAGS)} -- got {tags}")
            failures += 1
        sources = fm.get("sources") or []
        sc = fm.get("source_count")
        if not isinstance(sc, int):
            print(f"ERROR {relpath(n)}: source_count missing or not int (got {sc!r})")
            failures += 1
        elif sc != len(sources):
            print(f"ERROR {relpath(n)}: source_count={sc} but len(sources)={len(sources)}")
            failures += 1
        for ref in sources:
            target = resolve_source_ref(ref)
            if not target.exists():
                print(f"ERROR {relpath(n)}: source not found for {ref!r} (looked at {relpath(target)})")
                failures += 1
    if failures == 0:
        print("lint: ok")
        return 0
    print(f"lint: {failures} failure(s)")
    return 1


def _flip_processed_true(text: str) -> Optional[str]:
    """Return modified text with the first Processed:false flipped to true, or None if no change."""
    m = re.match(r"^(---\n)(.*?\n)(---\n)", text, flags=re.DOTALL)
    if not m:
        return None
    fm = m.group(2)
    new_fm, n = re.subn(r"(?m)^Processed:\s*false\s*$", "Processed: true", fm, count=1)
    if n == 0:
        new_fm, n = re.subn(r"(?m)^processed:\s*false\s*$", "processed: true", new_fm, count=1)
    if n == 0:
        return None
    return m.group(1) + new_fm + m.group(3) + text[m.end():]


def cmd_source_scan(args) -> int:
    sources = walk_raw_sources()
    coverage = compute_coverage()
    if args.accept_covered:
        flipped = 0
        for s in sources:
            text = s.read_text(encoding="utf-8")
            fm, _ = parse_frontmatter(text)
            already = bool(fm.get("Processed", fm.get("processed", False)))
            cov = coverage.get(relpath(s), [])
            if cov and not already:
                new_text = _flip_processed_true(text)
                if new_text is not None:
                    s.write_text(new_text, encoding="utf-8")
                    flipped += 1
        print(f"source-scan: flipped Processed=true on {flipped} covered source(s)")
    records = [_source_record(s, coverage) for s in sources]
    if args.update:
        SOURCE_MANIFEST.parent.mkdir(parents=True, exist_ok=True)
        with SOURCE_MANIFEST.open("w", encoding="utf-8") as f:
            for r in records:
                f.write(json.dumps(r, sort_keys=True) + "\n")
        print(f"source-scan: wrote {len(records)} manifest entries to {relpath(SOURCE_MANIFEST)}")
        return 0
    if not args.accept_covered:
        for r in records:
            mark = "x" if r["processed"] else " "
            tail = f" covered_by={len(r['covered_by'])}" if r["covered_by"] else ""
            print(f"[{mark}] {r['path']} -- {r['title']}{tail}")
    return 0


def cmd_source_lint(_args) -> int:
    failures = 0
    required = ["Title", "Reference", "Created", "Processed", "tags"]
    coverage = compute_coverage()
    for s in walk_raw_sources():
        fm, _ = _read(s)
        for field in required:
            if field not in fm:
                print(f"ERROR {relpath(s)}: missing required field '{field}'")
                failures += 1
        tags = fm.get("tags") or []
        if "source" not in [str(t) for t in tags]:
            print(f"ERROR {relpath(s)}: tags must include 'source' (got {tags})")
            failures += 1
        processed = bool(fm.get("Processed", False))
        cov = coverage.get(relpath(s), [])
        if processed and not cov:
            print(f"ERROR {relpath(s)}: marked Processed=true but no Wiki coverage")
            failures += 1
    if failures == 0:
        print("source-lint: ok")
        return 0
    print(f"source-lint: {failures} failure(s)")
    return 1


def cmd_source_delta(_args) -> int:
    sources = {relpath(p) for p in walk_raw_sources()}
    in_manifest: set[str] = set()
    if SOURCE_MANIFEST.exists():
        for line in SOURCE_MANIFEST.read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if not line:
                continue
            try:
                obj = json.loads(line)
            except json.JSONDecodeError:
                continue
            p = obj.get("path", "")
            if p:
                in_manifest.add(p)
    new = sorted(sources - in_manifest)
    gone = sorted(in_manifest - sources)
    if new:
        print("new sources (not in manifest):")
        for p in new:
            print(f"  + {p}")
    if gone:
        print("manifest entries with no source file:")
        for p in gone:
            print(f"  - {p}")
    if not new and not gone:
        print("source-delta: in sync")
    return 0


def cmd_source_coverage(_args) -> int:
    coverage = compute_coverage()
    sources = walk_raw_sources()
    if not sources:
        print("(no Raw sources yet)")
        return 0
    for s in sources:
        rp = relpath(s)
        covers = coverage.get(rp, [])
        mark = "x" if covers else " "
        print(f"[{mark}] {rp} -- {len(covers)} note(s)")
        for c in covers:
            print(f"        {c}")
    return 0


def cmd_search_catalog(args) -> int:
    if not CATALOG.exists():
        print(f"catalog not found at {relpath(CATALOG)} -- run `build` first", file=sys.stderr)
        return 1
    q = args.query.lower()
    hits = 0
    for line in CATALOG.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line:
            continue
        try:
            obj = json.loads(line)
        except json.JSONDecodeError:
            continue
        hay = " ".join([
            obj.get("path", ""),
            obj.get("title", ""),
            obj.get("tag", ""),
            " ".join(obj.get("topics", []) or []),
            " ".join(obj.get("sources", []) or []),
        ]).lower()
        if q in hay:
            hits += 1
            print(f"{obj.get('path')}  [{obj.get('tag')}]  {obj.get('title')}")
    if hits == 0:
        print("(no matches)")
    return 0


def cmd_log(args) -> int:
    date = dt.date.today().isoformat()
    if not LOG.exists():
        LOG.write_text("# Log\n", encoding="utf-8")
    with LOG.open("a", encoding="utf-8") as f:
        f.write(f"\n## {date} -- {args.title}\n\n{args.details}\n")
    print(f"log: appended entry '{args.title}'")
    return 0


# --- main ---------------------------------------------------------------

def main(argv: Optional[list[str]] = None) -> int:
    parser = argparse.ArgumentParser(prog="wiki_tool")
    sub = parser.add_subparsers(dest="cmd", required=True)
    sub.add_parser("doctor")
    sub.add_parser("build")
    sub.add_parser("lint")
    ss = sub.add_parser("source-scan")
    ss.add_argument("--update", action="store_true",
                    help="write Schema/source-manifest.jsonl")
    ss.add_argument("--accept-covered", action="store_true",
                    help="flip Processed=true on sources that are now covered")
    sub.add_parser("source-lint")
    sub.add_parser("source-delta")
    sub.add_parser("source-coverage")
    sc = sub.add_parser("search-catalog")
    sc.add_argument("--query", required=True)
    lg = sub.add_parser("log")
    lg.add_argument("--title", required=True)
    lg.add_argument("--details", required=True)
    args = parser.parse_args(argv)
    handlers = {
        "doctor": cmd_doctor,
        "build": cmd_build,
        "lint": cmd_lint,
        "source-scan": cmd_source_scan,
        "source-lint": cmd_source_lint,
        "source-delta": cmd_source_delta,
        "source-coverage": cmd_source_coverage,
        "search-catalog": cmd_search_catalog,
        "log": cmd_log,
    }
    return handlers[args.cmd](args)


if __name__ == "__main__":
    sys.exit(main())
