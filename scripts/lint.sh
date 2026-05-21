#!/usr/bin/env bash
set -u

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT" || exit 1

status=0

report() {
  printf '%s\n' "$1"
  status=1
}

if [[ ! -d Wiki ]]; then
  report "Missing Wiki/ directory."
fi

if [[ ! -f index.md ]]; then
  report "Missing index.md."
fi

shopt -s nullglob
wiki_files=(Wiki/*.md)

for file in "${wiki_files[@]}"; do
  first_line="$(sed -n '1p' "$file")"
  if [[ "$first_line" != "---" ]]; then
    report "Missing frontmatter fence: $file"
    continue
  fi

  frontmatter="$(awk 'NR == 1 { next } /^---$/ { exit } { print }' "$file")"
  for field in type title created updated sources related; do
    if ! grep -Eq "^${field}:" <<<"$frontmatter"; then
      report "Missing frontmatter field '$field': $file"
    fi
  done
done

link_sources=()
[[ -d Wiki ]] && link_sources+=(Wiki)
[[ -f index.md ]] && link_sources+=(index.md)
[[ -f log.md ]] && link_sources+=(log.md)

if ((${#link_sources[@]} > 0)); then
  while IFS=: read -r file line match; do
    target="${match#\[\[}"
    target="${target%\]\]}"
    target="${target%%|*}"
    target="${target%%#*}"
    target="${target%.md}"

    [[ -z "$target" ]] && continue

    if [[ ! -f "Wiki/${target}.md" ]]; then
      report "Broken wikilink in ${file}:${line}: [[${target}]]"
    fi
  done < <(grep -Rno '\[\[[^]]\+\]\]' "${link_sources[@]}" 2>/dev/null || true)
fi

if [[ -f index.md ]]; then
  for file in "${wiki_files[@]}"; do
    page="$(basename "$file" .md)"
    if ! grep -Fq "[[$page]]" index.md; then
      report "Orphan wiki page missing from index.md: $file"
    fi
  done
fi

if [[ "$status" -eq 0 ]]; then
  printf 'Wiki lint passed.\n'
fi

exit "$status"
