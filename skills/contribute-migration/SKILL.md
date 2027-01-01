---
name: contribute-migration
description: Package verified breaking changes, gotchas, or a new migration skill from a real upgrade session into a compliant PR against develop.
license: MIT
---

# Contribute a Migration

Turn verified upgrade findings into a small, compliant pull request against `develop`.

**Branch rule:** Always create a new Git branch from `origin/develop` before editing files (`git checkout -b feat/add-<name>` or `docs/gotcha-<name>`). Never target `main`.

## Guardrails

- **Zero hallucination:** Only include breaking changes, fixes, and edge cases verified from official docs, changelogs, or observed upgrade output.
- **Provenance rule:** Every breaking change and gotcha must cite:
  1. Exact affected version range (for example `pydantic 1.x -> 2.x`).
  2. Official upstream documentation, changelog, or release notes URL.
- **Hand-verified fixtures:** Write `fixtures/<skill>/expected/` from official migration guides. Never generate expected outputs by blindly copying scanner output.
- **Self-contained scripts:** Keep `detect.py` and `verify.py` Python 3.10+ stdlib only, read-only, offline, with zero cross-directory imports and no `os`, `subprocess`, `urllib`, `http`, `socket`, `requests`, `httpx`, `shutil`, `eval`, `exec`, or `__import__`.

## Workflow

### 1. Extract Verified Findings

Review `git diff`, test failures, and session notes to separate:
- Confirmed breaking changes (old API -> new API).
- Production gotchas (silent failures, runtime traps, version-specific quirks).
- Official upstream doc URLs proving each item.

Drop anything speculative or unverified.

### 2. Choose the Contribution Tier

| Tier | When to Use | Files to Touch |
| :--- | :--- | :--- |
| **Tier 1: Gotcha-only** | Adding 1+ verified traps to an existing skill | `skills/<eco>/<skill>/references/gotchas.md` |
| **Tier 2: New skill** | Adding a new package migration playbook | Scaffold via `scripts/new_skill.py` + `README.md` |
| **Tier 3: Fixture-backed Gold PR** | New or updated skill with verified tests | Tier 2 + `fixtures/<skill>/before/`, `fixtures/<skill>/expected/`, `tests/test_skills_fixtures.py` |

### 3. Scaffold (Tier 2 and Tier 3 Only)

Run from the repository root:

```bash
python scripts/new_skill.py --ecosystem <eco> --name <pkg-vX-to-vY> --from <X.x> --to <Y.x>
```

Then fill in:
- `SKILL.md` (`<= 200` lines, kebab-case `name` matching folder, valid `YYYY-MM-DD` `last_verified`, 4-phase headings, new-branch warning).
- `scripts/detect.py` and `scripts/verify.py` conforming to `docs/scanner-schema.md`.
- `references/breaking-changes.md` and `references/gotchas.md` with version ranges and official links.
- Add the new skill row to `README.md`.

### 4. Validate Locally

Run before committing:

```bash
python scripts/validate_skills.py --include-template
python scripts/check_repo.py
python -m unittest discover -s tests -v
```

Fix every error before continuing. Never disable tests or weaken validators.

### 5. Commit and Open the PR

- Add a short credit line under `[Unreleased]` in `CHANGELOG.md`.
- Check `git status` and run `python -B scripts/ci_check.py --clean-tree` after committing.
- Open the PR against **`develop`** (not `main`) and complete `.github/pull_request_template.md`.
