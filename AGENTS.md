# AGENTS.md — Instructions for AI Coding Agents

## When Executing a Migration Skill

1. **Always work on a new Git branch** (`git checkout -b chore/migrate-<pkg>-v<to>`) before changing files.
2. **Follow the 4 phases in order:**
   - Run `scripts/detect.py <target> --json` (or plain text) first and report the blast radius.
   - Run official ecosystem codemods before manual edits.
   - Read `references/breaking-changes.md` and `references/gotchas.md` only for patterns that appear in findings.
   - Run `scripts/verify.py <target>` plus the repo's typecheck/build/test commands.
3. **Never declare a migration complete** while `verify.py` exits `1` (`error`-severity findings remain). Advisory `warning` findings do not block completion, but review and summarize them for the user.
4. **Never invent or bypass checks** — do not delete tests or silence errors just to make verification pass.

## When Contributing to This Repository

- Open all pull requests against **`develop`** (do not target `main`; `main` is updated from `develop` on major releases).
- Every skill lives at `skills/<ecosystem>/<skill-name>/` and must stay **self-contained** (zero cross-directory imports).
- Required files: `SKILL.md` (<= 200 lines), `scripts/detect.py`, `scripts/verify.py`, `references/breaking-changes.md`, `references/gotchas.md`.
- Scanner scripts (`detect.py`, `verify.py`) MUST be:
  - Python 3.10+ stdlib only (no third-party imports).
  - Strictly read-only and offline (no file writes, no `os`, `subprocess`, `urllib`, `http`, `socket`, `eval`, `exec`, `shutil.rmtree`). `scripts/validate_skills.py` holds the full list; use `pathlib` in place of `os`.
  - Exit codes: `detect.py` → `0` clean, `1` findings present, `2` invalid target; `verify.py` → `0` zero `error` findings, `1` errors remain, `2` invalid target.
- Every breaking change or gotcha must cite exact version ranges and an official upstream documentation link.
- Run before opening a PR:
  ```bash
  python scripts/validate_skills.py
  python -m unittest discover -s tests -v
  ```
