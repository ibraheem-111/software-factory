#!/usr/bin/env python3
"""Pre-commit safety scanner.

Fails on:
  - obvious secrets (API keys, private keys, SSH keys, bearer tokens)
  - machine-local paths (user home directories)
  - tracked plugin/cache state that shouldn't be committed
"""
from __future__ import annotations

import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SELF_NAME = Path(__file__).name

SECRET_PATTERNS: list[tuple[str, re.Pattern]] = [
    ("aws-access-key-id", re.compile(r"\bAKIA[0-9A-Z]{16}\b")),
    ("aws-secret-access-key", re.compile(
        r"(?i)aws_secret_access_key\s*[:=]\s*['\"]?([A-Za-z0-9/+=]{30,})")),
    ("openai-api-key", re.compile(r"\bsk-(?:proj-)?[A-Za-z0-9_\-]{30,}\b")),
    ("anthropic-api-key", re.compile(r"\bsk-ant-[A-Za-z0-9_\-]{30,}\b")),
    ("private-key-block", re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----")),
    ("ssh-public-block", re.compile(r"ssh-(?:rsa|ed25519|dss)\s+AAAA[0-9A-Za-z+/]{40,}")),
    ("github-token", re.compile(r"\b(?:ghp|gho|ghu|ghs|ghr)_[A-Za-z0-9]{30,}\b")),
    ("slack-token", re.compile(r"\bxox[abprs]-[A-Za-z0-9\-]{10,}\b")),
    ("generic-bearer", re.compile(r"(?i)authorization:\s*bearer\s+[A-Za-z0-9._\-]{20,}")),
]

LOCAL_PATH_PATTERNS: list[tuple[str, re.Pattern]] = [
    ("user-home-linux", re.compile(r"/home/[A-Za-z0-9_][A-Za-z0-9_\-.]+/")),
    ("user-home-mac", re.compile(r"/Users/[A-Za-z0-9_][A-Za-z0-9_\-.]+/")),
    ("user-home-windows", re.compile(r"[A-Z]:\\\\Users\\\\[A-Za-z0-9_][A-Za-z0-9_\-.]+")),
]

FORBIDDEN_PATHS = {
    ".obsidian/workspace.json",
    ".obsidian/workspace-mobile.json",
    ".obsidian/workspaces.json",
    ".obsidian/cache",
    ".obsidian/.trash",
    ".DS_Store",
}

# Only these extensions are scanned for secret/local-path patterns.
SCAN_EXTS = {".md", ".py", ".sh", ".json", ".yaml", ".yml",
             ".toml", ".ini", ".txt", ".cfg", ".env"}

# Directories whose contents we skip during content scanning.
SKIP_DIRS = {".obsidian", ".git", ".agents", "_templates"}


def tracked_files() -> list[Path]:
    try:
        out = subprocess.check_output(
            ["git", "-C", str(ROOT), "ls-files"], stderr=subprocess.DEVNULL,
        ).decode("utf-8", errors="replace")
    except (subprocess.CalledProcessError, FileNotFoundError):
        return [p for p in ROOT.rglob("*") if p.is_file() and ".git" not in p.parts]
    files: list[Path] = []
    for rel in out.splitlines():
        rel = rel.strip()
        if not rel:
            continue
        p = ROOT / rel
        if p.is_file():
            files.append(p)
    return files


def _snippet(text: str, m: re.Match) -> str:
    start = max(0, m.start() - 12)
    end = min(len(text), m.end() + 12)
    return text[start:end].replace("\n", " ")


def main() -> int:
    failures = 0
    files = tracked_files()
    rels = {p.relative_to(ROOT).as_posix() for p in files}
    for fp in FORBIDDEN_PATHS:
        for r in rels:
            if r == fp or r.startswith(fp + "/"):
                print(f"ERROR forbidden path tracked: {r}")
                failures += 1
    for p in files:
        rel = p.relative_to(ROOT).as_posix()
        if p.name == SELF_NAME:
            continue
        if any(part in SKIP_DIRS for part in p.relative_to(ROOT).parts):
            continue
        if p.suffix.lower() not in SCAN_EXTS:
            continue
        try:
            text = p.read_text(encoding="utf-8", errors="replace")
        except OSError:
            continue
        for name, pat in SECRET_PATTERNS:
            m = pat.search(text)
            if m:
                print(f"ERROR potential secret ({name}) in {rel}: ...{_snippet(text, m)}...")
                failures += 1
        for name, pat in LOCAL_PATH_PATTERNS:
            m = pat.search(text)
            if m:
                print(f"ERROR machine-local path ({name}) in {rel}: {m.group(0)!r}")
                failures += 1
    if failures == 0:
        print("audit_public: ok")
        return 0
    print(f"audit_public: {failures} issue(s)")
    return 1


if __name__ == "__main__":
    sys.exit(main())
