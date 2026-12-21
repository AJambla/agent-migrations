# Contributing to agent-migrations

Welcome! This repository is built so both **human developers** and **AI coding agents** can contribute verified migration knowledge with minimal friction.

## Three Contribution Tiers

### Tier 1 — Gotcha-only PR (2 minutes)
Add a single production edge case you survived to `skills/<ecosystem>/<skill>/references/gotchas.md`:
- **Symptom:** exact error or silent failure
- **Cause:** why it happens in the new version
- **Verified Fix:** minimal Before / After snippet
- **Provenance:** version range + official changelog/doc link

### Tier 2 — New Migration Skill PR
1. Copy `skills/_template/` to `skills/<ecosystem>/<package>-<from>-to-<to>/`.
2. Update `SKILL.md` frontmatter (`name` must match the folder name in kebab-case, `<= 200` lines).
3. Fill in `scripts/detect.py`, `scripts/verify.py`, `references/breaking-changes.md`, and `references/gotchas.md`.
4. Keep scripts **stdlib-only, read-only, offline, and self-contained** (see [AGENTS.md](AGENTS.md)).
5. Run `python scripts/validate_skills.py`.

### Tier 3 — Fixture-backed Gold PR
Include minimal sample projects under `fixtures/<skill-name>/before/` and `fixtures/<skill-name>/expected/` plus tests in `tests/test_skills_fixtures.py` proving:
- `detect.py before/` exits `1` and reports valid `--json` output.
- `verify.py before/` exits `1`.
- `verify.py expected/` exits `0`.

## Provenance Rule

Every breaking change and gotcha **must** include:
1. Affected version range (e.g., `pydantic 1.x → 2.x`).
2. A link to the official migration guide, changelog, or release notes.

## Branching & Pull Requests

- Target all pull requests against **`develop`** (not `main`).
- `main` is reserved for major releases and receives updates merged from `develop`.

## Local Checks

```bash
python scripts/validate_skills.py
python -m unittest discover -s tests -v
```
