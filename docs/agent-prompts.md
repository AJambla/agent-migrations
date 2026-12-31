# Agent Prompts

Copy-paste prompts for running `agent-migrations` skills in Claude Code, Cursor, Codex CLI, Gemini CLI, or GitHub Copilot.

Replace `<skill-path>` (for example `skills/python/pydantic-v1-to-v2`) and `<target-path>` (for example `.`) with your values.

## 1. Run a Full Migration (4-Phase Contract)

```text
Follow <skill-path>/SKILL.md to migrate <target-path>.

Rules:
1. Create a new git branch (chore/migrate-<pkg>-v<to>) before editing any file.
2. Run `python <skill-path>/scripts/detect.py <target-path> --json` first and report the blast radius.
3. Run the official ecosystem codemod listed in SKILL.md before manual edits.
4. Read `<skill-path>/references/breaking-changes.md` and `gotchas.md` only for rules that appear in findings.
5. Run `python <skill-path>/scripts/verify.py <target-path>` plus the repo's typecheck, build, and test commands.
6. Do not finish while `verify.py` exits 1. Summarize any remaining advisory warnings.
```

## 2. Preflight Detection Only (Read-Only)

```text
Do not edit any files.
Run `python <skill-path>/scripts/detect.py <target-path> --json`.
Summarize the total findings, error vs warning counts, and affected files grouped by rule_id.
If you do not know which skill applies, run `python scripts/detect_stack.py <target-path>` first.
```

## 3. Contribute a Verified Gotcha Back

```text
Follow `skills/contribute-migration/SKILL.md` to package the migration gotcha we just fixed.

Include:
- Symptom (exact error or silent runtime failure)
- Cause in the new version
- Minimal Before / After fix
- Exact version range and official upstream documentation link

Keep the PR targeted at `develop` and run `python -B scripts/ci_check.py --clean-tree` before finishing.
```
