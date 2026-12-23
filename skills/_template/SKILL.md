---
name: example-migration
description: Replace with what this skill migrates and when an agent should trigger it.
license: MIT
compatibility: Requires python3 (3.10+).
metadata:
  ecosystem: python
  from_version: "1.x"
  to_version: "2.x"
  risk_level: medium
  last_verified: "2026-12-21"
---

# Example Migration (1.x -> 2.x)

Copy `skills/_template/` to `skills/<ecosystem>/<pkg>-<from>-to-<to>/`, rename `name` to match your folder name, and replace placeholders.

> **Safety first:** Create a new Git branch (`git checkout -b chore/migrate-<pkg>-v<to>`) before modifying files.

## Phase 1: Preflight / Detect

Run the read-only scanner before making any edits:

```bash
python scripts/detect.py <target-dir>
```

Use `--json` (or `--format json`) for structured output conforming to the canonical scanner schema (`docs/scanner-schema.md`). Report affected files, errors, and warnings to the user.

## Phase 2: Codemod (Mechanical Pass)

Run the official ecosystem codemod first instead of manually editing repetitive syntax:

```bash
# Replace with official codemod command
```

## Phase 3: Manual Checklist (Semantic Pass)

Review the remaining findings against:
- [breaking-changes.md](references/breaking-changes.md)
- [gotchas.md](references/gotchas.md)

## Phase 4: Verification Gate

Do not declare the migration complete until `verify.py` exits `0` AND the project's tests pass:

```bash
python scripts/verify.py <target-dir>
# Run target repo typecheck/build/test commands here
```
