---
name: pydantic-v1-to-v2
description: Migrate Python codebases from Pydantic v1 to v2 without hallucinating deprecated APIs or leaving half-migrated models. Use when upgrading pydantic 1.x to 2.x or fixing Pydantic v1 deprecation warnings.
license: MIT
compatibility: Requires python3 (3.10+). Optional: bump-pydantic (pipx/uvx) for mechanical rewrites.
metadata:
  ecosystem: python
  from_version: "1.x"
  to_version: "2.x"
  risk_level: medium
  last_verified: "2026-12-21"
---

# Pydantic v1 -> v2 Migration

Executable playbook for migrating Python repositories from Pydantic v1 to v2 using official codemods, targeted manual fixes, and a zero-leftover verification gate.

> **Safety first:** Create a new Git branch (`git checkout -b chore/migrate-pydantic-v2`) before modifying files.

## Phase 1: Preflight / Detect

Scan the target repository (read-only) and report the blast radius before editing:

```bash
python scripts/detect.py <target-dir>
# Structured JSON for agents/CI:
python scripts/detect.py <target-dir> --json
```

Also inspect `pyproject.toml` / `requirements*.txt` for `pydantic<2` pins and check whether `BaseSettings` is used (it moved to `pydantic-settings`).

## Phase 2: Codemod (Mechanical Pass)

Run the official `bump-pydantic` codemod first instead of hand-editing repetitive v1 calls:

```bash
# Preferred (isolated runner):
uvx bump-pydantic <target-dir>
# Or with pipx:
pipx run bump-pydantic <target-dir>
```

Re-run `python scripts/detect.py <target-dir>` after the codemod to see what remains.

## Phase 3: Manual Checklist (Semantic Pass)

Handle remaining findings and behavioral changes using:
- [breaking-changes.md](references/breaking-changes.md) — Old API -> New API mapping table (`PYD-001`–`PYD-010`)
- [gotchas.md](references/gotchas.md) — High-frequency runtime traps (`@field_validator` `classmethod`, `BaseSettings`, `Optional` defaults, JSON mode)

## Phase 4: Verification Gate

**Always review diffs in high-risk areas**, even when all checks pass.
- Check settings, configuration defaults and application entry points for changes in startup behavior.
- Review authentication and permission checks for changes in who can access each operation.
- Compare billing and payment calculations and check public API schemas for compatibility.

Do **not** declare the migration complete until `verify.py` exits `0` (zero `error`-severity findings) and the project's test/typecheck commands pass:

```bash
python scripts/verify.py <target-dir>
# Then run the target repo's own checks (e.g. pytest, mypy, ruff)
```

Review any remaining `warning`-severity findings and summarize them clearly for the user.
