# Lint Skill

Use this when the user says "lint" or asks for wiki hygiene.

## Procedure

1. Run `scripts/lint.sh`.
2. Read each finding.
3. Fix clear issues:
   - broken `[[wikilinks]]`
   - missing required frontmatter on `Wiki/*.md`
   - `Wiki/*.md` pages missing from `index.md`
4. Re-run `scripts/lint.sh`.
5. Report remaining issues if any cannot be fixed safely.

Do not edit files under `Raw/` while linting.

