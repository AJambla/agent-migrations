# Feature Specification — agent-migrations

This document catalogs every feature of `agent-migrations`, grouped by delivery milestone.

---

## 1. v0.1 MVP Features

### 1.1 Standard 4-Phase Migration Playbooks
Every skill under `skills/<ecosystem>/<skill-name>/` enforces a uniform lifecycle:
1. **Preflight / Detect (`scripts/detect.py`):** Scans the target repository before edits and reports every matching deprecated API with file path, line number, rule ID, severity (`error` | `warning`), message, and replacement hint.
2. **Codemod (Mechanical Pass):** Directs the agent to execute official deterministic codemods first (e.g., `bump-pydantic`, `npx codemod@latest react/19/migration-recipe`) instead of wasting tokens on manual renames.
3. **Manual Checklist (Semantic Pass):** Concise guidance linked to `references/breaking-changes.md` and `references/gotchas.md` for behavioral changes codemods cannot safely automate.
4. **Verification Gate (`scripts/verify.py`):** Blocks completion until zero `error`-severity deprecated patterns remain, paired with target project typecheck/build/test commands.

### 1.2 Progressive Disclosure Skill Format (`agentskills.io`)
- Lightweight YAML frontmatter (`name`, `description`, `license`, `compatibility`, `metadata`) lets agents discover relevant skills without loading full docs.
- Hard `<= 200` line limit on `SKILL.md` prevents context bloat.
- Deep tables, before/after snippets, and production gotchas live in `references/` and are read on demand.

### 1.3 Zero-Dependency Skill Validator (`scripts/validate_skills.py`)
- Pure Python 3 stdlib YAML-subset frontmatter parser (no PyYAML required).
- Enforces kebab-case `name` matching directory name (`<= 64` chars) and non-empty `description` (`<= 1024` chars).
- Verifies required `metadata` keys: `ecosystem`, `from_version`, `to_version`, `risk_level`, `last_verified`.
- Verifies 4-phase headings, required companion files (`scripts/detect.py`, `scripts/verify.py`, `references/breaking-changes.md`, `references/gotchas.md`), valid relative Markdown links, and valid Python syntax via `py_compile`.

### 1.4 Starter Migration Skills (v0.1)
- **`python/pydantic-v1-to-v2`:** Covers rules `PYD-001`–`PYD-010` (`@validator`, `@root_validator`, `.dict()`, `.json()`, `.parse_obj()`, `.parse_raw()`, `BaseSettings`, `class Config:`, `__fields__`, `orm_mode = True`).
- **`js/react-18-to-19`:** Covers rules `R19-001`–`R19-010` (`ReactDOM.render`, `ReactDOM.hydrate`, `unmountComponentAtNode`, `findDOMNode`, `useFormState`, `defaultProps`, `.propTypes`, `contextTypes`/`childContextTypes`, `forwardRef`, `react-test-renderer`).

### 1.5 Dual-Contributor Workflows (Humans & AI Agents)
- **`skills/_template/`:** Copy-paste starter package for new migration skills.
- **`AGENTS.md`:** Machine-friendly playbook instructing coding agents how to run skills safely and how to contribute.
- **`CONTRIBUTING.md`:** Three-tier contribution ladder:
  - *Tier 1:* Gotcha-only PR (`references/gotchas.md`).
  - *Tier 2:* New Migration Skill PR (passes `validate_skills.py`).
  - *Tier 3:* Fixture-backed Gold PR (`fixtures/<skill>/before/` + `expected/` + tests).
- **GitHub Templates:** `request-migration.yml`, `report-gotcha.yml`, and `pull_request_template.md`.

### 1.6 Fixture Testing & Automated CI
- Minimal `fixtures/<skill>/before/` and `expected/` sample projects proving scripts detect real issues and pass clean migrations.
- `tests/test_validate_skills.py` and `tests/test_skills_fixtures.py` using stdlib `unittest`.
- `.github/workflows/validate.yml` running validator + tests across Python `3.10` and `3.12`.

---

## 2. Planned Future Features (v0.2 – v0.3)

| Feature | Milestone | Description |
| :--- | :--- | :--- |
| **`js/tailwind-v3-to-v4`** | v0.2 | CSS-first `@theme` migration, `@tailwind` directive removal, deprecated utility mapping. |
| **`js/nextjs-14-to-16`** | v0.2 | Async `params`/`searchParams`/`cookies`/`headers`, middleware shifts, `@next/codemod` orchestration. |
| **`python/langchain-to-langgraph`** | v0.2 | Migrating legacy `AgentExecutor` & chains to `StateGraph`, checkpointers, and streaming. |
| **`contribute-migration` Meta-Skill** | v0.2 | Lets an AI agent distill gotchas & fixes from a completed migration session into a compliant PR. |
| **Generated `catalog.json`** | v0.2 | CI-generated machine-readable index of all skills, versions, ecosystems, and rule counts. |
| **AST-Aware Rule Packs** | v0.3 | Optional `ast-grep`, `GritQL`, or `libcst` rules to eliminate regex false positives in comments/strings. |
| **Multi-Hop Upgrade Graph** | v0.3 | Automatically chains intermediate skills (e.g., `v13 → v14 → v15 → v16`). |
| **Agent Benchmark Harness** | v0.3 | Measures migration pass rate, leftover deprecated APIs, and token cost (raw LLM vs skill-guided). |
| **Static Directory Site & `skills.sh`** | v0.3 | Searchable GitHub Pages browser generated from `catalog.json` + official registry listing. |
| **Renovate / Dependabot Hook** | v0.3 | GitHub Action that detects major version bump PRs and attaches the matching migration skill. |
