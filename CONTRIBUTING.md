# Contributing to agent-migrations

Welcome! This repository is built so both **human developers** and **AI coding agents** can contribute verified migration knowledge with minimal friction.

If you are using an AI coding agent to package findings from a real upgrade session, point it to [`skills/contribute-migration/SKILL.md`](skills/contribute-migration/SKILL.md).

## Three Contribution Tiers

### Tier 1 — Gotcha-only PR (2 minutes)
Add a single production edge case you survived to `skills/<ecosystem>/<skill>/references/gotchas.md`:
- **Symptom:** exact error or silent failure
- **Cause:** why it happens in the new version
- **Verified Fix:** minimal Before / After snippet
- **Provenance:** version range + official changelog/doc link

### Tier 2 — New Migration Skill PR
1. From the repository root, run `python scripts/new_skill.py --ecosystem js --name vite-v5-to-v6 --from 5.x --to 6.x` with your own package and versions. This copies the template files and creates empty `before/` and `expected/` fixture directories. It refuses to overwrite either destination.
2. Replace the sample description and check the provisional risk level and verification date in `SKILL.md` (`name` must match the folder name in kebab-case, `<= 200` lines).
3. Fill in `scripts/detect.py`, `scripts/verify.py`, `references/breaking-changes.md`, and `references/gotchas.md`.
4. Keep scripts **stdlib-only, read-only, offline, and self-contained** (see [AGENTS.md](AGENTS.md)).
5. Conform scanner JSON output to the canonical schema in [docs/scanner-schema.md](docs/scanner-schema.md).
6. Run `python scripts/validate_skills.py`.

### Tier 3 — Fixture-backed Gold PR
Include minimal sample projects under `fixtures/<skill-name>/before/` and `fixtures/<skill-name>/expected/` plus tests in `tests/test_skills_fixtures.py` proving:
- `detect.py before/` exits `1` and reports valid `--json` output.
- `verify.py before/` exits `1`.
- `verify.py expected/` exits `0`.

**Hand-verified truth rule:** Write and review `fixtures/<skill-name>/expected/` and rule assertions directly against the **official upstream migration guide** — never generate expected results simply by accepting the scanner's own output.

## Provenance Rule

Every breaking change and gotcha **must** include:
1. Affected version range (e.g., `pydantic 1.x → 2.x`).
2. A link to the official migration guide, changelog, or release notes.

## Branching & Pull Requests

- Target all pull requests against **`develop`** (not `main`).
- `main` is reserved for major releases and receives updates merged from `develop`.
- Keep at most **2 open pull requests** at a time per contributor (maintainers and bots are exempt). Additional PRs are automatically closed by CI until an existing one is merged or closed.
- Add a short credit line to `CHANGELOG.md` under `[Unreleased]` (e.g., `- Add gotcha for X by @username in #PR`).

## Local Checks

Run the exact same gate CI runs with a single command:

```bash
python -B scripts/ci_check.py --clean-tree
```

Individual checks:

```bash
python scripts/validate_skills.py --include-template
python scripts/check_repo.py
python -m unittest discover -s tests -v
```

## Troubleshooting & FAQ

- **`verify.py` exits `0` even though warnings printed:** Intentional — `verify.py` fails (`1`) only on `error`-severity findings; `detect.py` exits `1` on any finding (`error` or `warning`).
- **Windows PowerShell 5.1:** Use `;` rather than `&&` to chain commands, and keep edited files UTF-8 encoded.
- **Single-skill installs:** `npx skills add` installs one self-contained skill directory, so scripts inside `skills/<eco>/<name>/scripts/` must never import across skill folders.
- **PR checks fail on `main` vs `develop`:** Always branch from and target **`develop`**; `main` only receives release merges.
