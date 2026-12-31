---
name: tailwind-v3-to-v4
description: Upgrade a Tailwind CSS 3.x project to 4.x. Scan stylesheets and JavaScript or TypeScript components for removed directives, older utilities, configuration and visual changes.
license: MIT
compatibility: Python 3.10+ for the offline checks. Node.js 20+ for the official upgrade tool.
metadata:
  ecosystem: js
  from_version: "3.x"
  to_version: "4.x"
  risk_level: medium
  last_verified: "2026-12-31"
---

# Tailwind CSS 3.x to 4.x

Create a new Git branch (`git switch -c chore/migrate-tailwind-v4`) before modifying files.
Start with a clean working tree. Record a passing build and screenshots of representative
pages, including keyboard focus. Confirm the target browsers meet the
[v4 requirements](https://tailwindcss.com/docs/upgrade-guide#browser-requirements).

## Phase 1. Preflight and detection

Run from the installed skill directory with an absolute path to the application.

```sh
python scripts/detect.py /path/to/app --json
```

Summarize affected files, blocking errors and advisory warnings. Check the installed
`tailwindcss` version, CSS entry points, build integration and any custom plugins.
The scanner reads CSS and JS/TS (including JSX and TSX). It recognizes `@apply`
and literal `class` or `className` assignments. Review templates in other languages,
computed class names, custom prefixes and class-building helpers separately.
Use `--exclude` for unrelated subprojects.

## Phase 2. Official codemod

In the application root, use Node.js 20 or later to run the
[official upgrade tool](https://tailwindcss.com/docs/upgrade-guide#using-the-upgrade-tool).

```sh
npx @tailwindcss/upgrade
```

This step can download packages and edit files. Review the diff, lockfile, plugin
setup and stylesheet imports. Run the detector again to narrow the manual work.

## Phase 3. Manual checklist

Consult the matching [breaking changes](references/breaking-changes.md) and
[gotchas](references/gotchas.md) for the remaining findings.

- Consolidate the old layer directives at the stylesheet entry point.
- Move design tokens to `@theme` or confirm the remaining JS config is loaded explicitly.
- Replace removed utilities, keeping variant prefixes on the right states.
- Compare shadows, focus indicators and ring colors to the baseline before changing
  still-valid utilities. Record intentional changes.

## Phase 4. Verification

```sh
python scripts/verify.py /path/to/app --json
```

Both scripts return 2 for a missing target. Detection returns 1 for any finding.
Verification returns 1 for remaining errors and 0 when only warnings or no findings
remain. Review warnings even after a zero exit code. Rebuild the application's CSS,
run its typecheck and tests and compare screenshots including keyboard focus and
forced colors. Require a clean verification and passing project checks before completion.
