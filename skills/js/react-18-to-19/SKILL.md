---
name: react-18-to-19
description: Migrate JavaScript and TypeScript codebases from React 18 to React 19 without leaving removed APIs or deprecated patterns behind. Use when upgrading react and react-dom from 18.x to 19.x.
license: MIT
compatibility: Requires python3 (3.10+). Optional: Node.js/npx for official react/19 codemods.
metadata:
  ecosystem: js
  from_version: "18.x"
  to_version: "19.x"
  risk_level: medium
  last_verified: "2026-12-21"
---

# React 18 -> 19 Migration

Executable playbook for migrating React applications and libraries from 18.x to 19.x using official codemods, semantic checklists, and a zero-leftover verification gate.

> **Safety first:** Create a new Git branch (`git checkout -b chore/migrate-react-19`) before modifying files.

## Phase 1: Preflight / Detect

Scan the target repository (read-only) and report the blast radius before editing:

```bash
python scripts/detect.py <target-dir>
# Structured JSON for agents/CI:
python scripts/detect.py <target-dir> --json
```

Check `package.json` for `react`, `react-dom`, `@types/react`, `@types/react-dom`, and `react-test-renderer` pins.

## Phase 2: Codemod (Mechanical Pass)

Run the official React 19 codemod recipe (and TypeScript types codemod if using TS):

```bash
npx codemod@latest react/19/migration-recipe
# If using TypeScript:
npx types-react-codemod@latest preset-19 ./src
```

Re-run `python scripts/detect.py <target-dir>` after codemods to list remaining manual items.

## Phase 3: Manual Checklist (Semantic Pass)

Walk through remaining findings and behavioral changes using:
- [breaking-changes.md](references/breaking-changes.md) — Old API -> New API mapping table (`R19-001`–`R19-010`)
- [gotchas.md](references/gotchas.md) — High-frequency runtime traps (`useRef` arg, `useActionState`, `forwardRef` cleanup, JSX transform)

## Phase 4: Verification Gate

**Always review diffs in high-risk areas**, even when all checks pass.
- Check settings, configuration defaults and application entry points for changes in startup behavior.
- Review authentication and permission checks for changes in who can access each operation.
- Compare billing and payment calculations and check public API schemas for compatibility.

Do **not** declare the migration complete until `verify.py` exits `0` (zero `error`-severity findings) and the project's build/typecheck/test commands pass:

```bash
python scripts/verify.py <target-dir>
# Then run target repo checks (e.g. npm run typecheck, npm test, npm run build)
```

Review any advisory `warning`-severity findings (such as `forwardRef` usage) and summarize them for the user.
