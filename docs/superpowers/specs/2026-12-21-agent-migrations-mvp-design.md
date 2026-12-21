# agent-migrations — v0.1 MVP Design Spec

**Date:** 2026-12-21
**Status:** Draft for Review
**License:** MIT

---

## 1. Purpose & Problem Statement

Coding agents fail at major framework/library upgrades in predictable ways:
1. **Stale training bias:** Agents emit deprecated APIs because legacy code dominates training data.
2. **Silent runtime regressions:** Semantically changed APIs compile cleanly but break at runtime.
3. **Half-migrations:** Agents patch the first visible error while leaving helpers, configs, and tests on old APIs.
4. **LLM-vs-codemod mismatch:** Hand-editing hundreds of files wastes tokens and introduces drift; raw codemods break on custom edge cases.

`agent-migrations` solves this with **executable, fixture-verified migration playbook skills** built on the open `agentskills.io` (`SKILL.md`) standard. Every skill pairs deterministic scripts (detect + verify + official codemod guidance) with concise, version-pinned semantic checklists.

## 2. Architecture & Repository Layout

```text
agent-migrations/
├── .github/
│   ├── ISSUE_TEMPLATE/
│   │   ├── report-gotcha.yml
│   │   └── request-migration.yml
│   ├── pull_request_template.md
│   └── workflows/
│       └── validate.yml
├── Project-docs/                      # Product, API, architecture, security & GSD docs
│   └── .planning/                     # GSD project memory, roadmap & requirements
├── docs/
│   └── superpowers/                   # Design specs & implementation plans
├── fixtures/                          # Minimal before/expected sample projects for CI
│   ├── pydantic-v1-to-v2/
│   │   ├── before/app_models.py
│   │   └── expected/app_models.py
│   └── react-18-to-19/
│       ├── before/src/App.jsx
│       └── expected/src/App.jsx
├── scripts/
│   └── validate_skills.py             # Zero-dependency Python 3 stdlib skill validator
├── skills/
│   ├── _template/                     # Copy-paste starter for contributors
│   │   ├── SKILL.md
│   │   ├── references/
│   │   │   ├── breaking-changes.md
│   │   │   └── gotchas.md
│   │   └── scripts/
│   │       ├── detect.py
│   │       └── verify.py
│   ├── js/
│   │   └── react-18-to-19/
│   │       ├── SKILL.md
│   │       ├── references/
│   │       │   ├── breaking-changes.md
│   │       │   └── gotchas.md
│   │       └── scripts/
│   │           ├── detect.py
│   │           └── verify.py
│   └── python/
│       └── pydantic-v1-to-v2/
│           ├── SKILL.md
│           ├── references/
│           │   ├── breaking-changes.md
│           │   └── gotchas.md
│           └── scripts/
│               ├── detect.py
│               └── verify.py
├── tests/
│   ├── test_skills_fixtures.py        # Proves detect/verify work on before/ vs expected/
│   └── test_validate_skills.py        # Unit tests for validate_skills.py
├── .gitignore
├── AGENTS.md                          # Instructions for AI agents using/contributing to repo
├── CONTRIBUTING.md                    # 3-tier contribution guide for humans & agents
├── LICENSE                            # MIT License
└── README.md                          # Quickstart, install via npx skills, catalog table
```

## 3. Standard Skill Contract (`SKILL.md` 4-Phase Workflow)

### 3.1 YAML Frontmatter Specification
Compliant with `agentskills.io` and parseable by our zero-dependency Python validator:

```yaml
---
name: pydantic-v1-to-v2
description: Migrate Python codebases from Pydantic v1 to v2 without hallucinating deprecated APIs or leaving half-migrated models. Use when upgrading pydantic from 1.x to 2.x or fixing v1 deprecation warnings.
license: MIT
compatibility: Requires python3 (3.10+). Optional: bump-pydantic for mechanical rewrites.
metadata:
  ecosystem: python
  from_version: "1.x"
  to_version: "2.x"
  risk_level: medium
  last_verified: "2026-12-21"
---
```

Validation rules:
- `name`: required, matches parent directory name, regex `^[a-z0-9]+(-[a-z0-9]+)*$`, max 64 chars.
- `description`: required, non-empty, max 1024 chars, must explain *what* and *when to trigger*.
- `metadata`: required keys `ecosystem`, `from_version`, `to_version`, `risk_level`, `last_verified`.
- Line budget: `SKILL.md` <= 200 lines (move detailed examples/tables into `references/`).

### 3.2 Required 4-Phase Body Structure
Every migration `SKILL.md` must contain headings covering:
1. **Preflight / Detect** — Run `scripts/detect.py <target-dir>` to inspect dependency versions and list every file containing deprecated patterns before editing.
2. **Codemod (Mechanical Pass)** — Run the official ecosystem codemod first (e.g. `bump-pydantic` or `npx codemod@latest react/19/migration-recipe`), never waste tokens hand-editing repetitive renames.
3. **Manual Checklist (Semantic Pass)** — Walk through `references/breaking-changes.md` and `references/gotchas.md` for behavioral changes codemods cannot safely automate.
4. **Verification Gate** — Run `scripts/verify.py <target-dir>` (must exit `0` with zero remaining deprecated patterns) plus the target repo's test/typecheck/build commands.

### 3.3 Script CLI Contract (`detect.py` and `verify.py`)
Every skill's `detect.py` and `verify.py` must:
- Use **only Python 3 stdlib** (`argparse`, `pathlib`, `re`, `json`, `sys`).
- Accept a single positional `target` directory (default `.`) and optional `--json` flag.
- Skip standard ignored dirs (`.git`, `node_modules`, `.venv`, `venv`, `__pycache__`, `dist`, `build`, `.next`).
- Return structured findings (`file`, `line`, `rule_id`, `severity`, `message`, `replacement`).
- Exit codes:
  - `detect.py`: exits `0` when scan completes cleanly with 0 findings, `1` when deprecated patterns are found (so agents/CI can branch on it), `2` on invalid target path.
  - `verify.py`: exits `0` only when **zero** `error`-severity deprecated patterns remain, `1` if any remain, `2` on invalid target path.

## 4. Validator Design (`scripts/validate_skills.py`)

Zero-dependency Python 3 module providing:
- `parse_frontmatter(text: str) -> tuple[dict, str]` — lightweight YAML-subset parser supporting top-level `key: value` scalars and single-level nested mappings (`metadata:`).
- `validate_skill(skill_dir: Path) -> list[str]` — returns list of human-readable error strings (empty = valid). Checks:
  - `SKILL.md` exists and is <= 200 lines.
  - Frontmatter present, valid `name` / `description` / `metadata` fields, `name == skill_dir.name`.
  - Required 4-phase headings present (case-insensitive substring match for `preflight`/`detect`, `codemod`, `checklist`/`manual`, `verif`).
  - Required files exist: `scripts/detect.py`, `scripts/verify.py`, `references/breaking-changes.md`, `references/gotchas.md`.
  - Relative markdown links in `SKILL.md` point to existing files.
  - All `*.py` files in `scripts/` compile cleanly with `py_compile`.
- `validate_repo(skills_root: Path, include_template: bool = False) -> list[str]` — discovers `skills/<ecosystem>/<skill-name>/` directories (skipping `_template` unless `include_template=True`).
- CLI: `python scripts/validate_skills.py [--skills-dir skills] [--include-template]` — exits `0` if valid, `1` with clear error report if any skill fails.

## 5. Starter Skills Scope

### 5.1 `skills/python/pydantic-v1-to-v2`
Rules checked by `detect.py` & `verify.py`:
- `PYD-001` (error): `@validator(` → `@field_validator(...)` + `@classmethod`
- `PYD-002` (error): `@root_validator` → `@model_validator(mode="before" | "after")`
- `PYD-003` (error): `.dict(` → `.model_dump(`
- `PYD-004` (error): `.json(` → `.model_dump_json(` (flagged with care; note false-positive check in docs)
- `PYD-005` (error): `.parse_obj(` → `.model_validate(`
- `PYD-006` (error): `.parse_raw(` → `.model_validate_json(`
- `PYD-007` (error): `from pydantic import ... BaseSettings` → `from pydantic_settings import BaseSettings`
- `PYD-008` (error): `class Config:` inside model → `model_config = ConfigDict(...)`
- `PYD-009` (warning): `__fields__` → `model_fields`
- `PYD-010` (warning): `orm_mode = True` → `from_attributes=True`

### 5.2 `skills/js/react-18-to-19`
Rules checked by `detect.py` & `verify.py`:
- `R19-001` (error): `ReactDOM.render(` → `createRoot(...).render(...)`
- `R19-002` (error): `ReactDOM.hydrate(` → `hydrateRoot(...)`
- `R19-003` (error): `unmountComponentAtNode(` → `root.unmount()`
- `R19-004` (error): `findDOMNode(` → React refs
- `R19-005` (error): `useFormState` imported from `react-dom` → `useActionState` from `react`
- `R19-006` (warning): `defaultProps` on function components → ES default parameters
- `R19-007` (warning): `.propTypes =` → TypeScript types
- `R19-008` (warning): `contextTypes` / `childContextTypes` → `React.createContext`
- `R19-009` (warning): `forwardRef(` → pass `ref` directly as a prop (React 19)
- `R19-010` (warning): `react-test-renderer` import → `@testing-library/react`

## 6. Contribution Model (Humans & AI Agents)

Three tiers in `CONTRIBUTING.md`:
1. **Tier 1 — Gotcha-only PR:** Add one verified entry (Symptom → Cause → Fix → Version + Upstream link) to `references/gotchas.md`.
2. **Tier 2 — New Migration Skill PR:** Copy `skills/_template/`, fill out `SKILL.md`, `detect.py`, `verify.py`, `breaking-changes.md`, `gotchas.md`, pass `validate_skills.py`.
3. **Tier 3 — Fixture-backed Gold PR:** Add `fixtures/<skill>/before/` and `expected/` plus fixture tests proving both `detect.py` and `verify.py`.

## 7. Future Roadmap (Captured in `.planning/ROADMAP.md`)

- **v0.2:** `tailwind-v3-to-v4`, `nextjs-14-to-16`, `langchain-to-langgraph`, `contribute-migration` meta-skill, CI-generated `catalog.json`.
- **v0.3:** Optional `ast-grep`/`GritQL`/`libcst` rule packs, multi-hop upgrade chaining, agent benchmark harness, `skills.sh` directory + GitHub Pages site, Renovate/Dependabot PR integration.

## 8. Spec Self-Review

- Placeholders/TBDs: None.
- Internal consistency: Folder paths, frontmatter keys, rule IDs, and exit codes match across Sections 2–5.
- Scope: Right-sized for a single v0.1 MVP implementation plan (6 focused tasks).
- Ambiguity: Zero-dependency YAML parsing rules, exit codes, and `warning` vs `error` gating behavior in `verify.py` are explicitly pinned.
