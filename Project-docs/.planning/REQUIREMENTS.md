# Requirements — agent-migrations

## v0.1 MVP Requirements

### Core Repository & Governance (`CORE`)
- [x] `CORE-01`: MIT `LICENSE`, `.gitignore`, and contributor-friendly `README.md` documenting install via `npx skills add`, available skills, and the 4-phase contract.
- [x] `CORE-02`: `AGENTS.md` instructing AI coding agents how to execute migration skills safely and how to contribute verified gotchas or new skills.
- [x] `CORE-03`: `CONTRIBUTING.md` defining 3 contribution tiers (Gotcha-only PR, New Migration Skill PR, Fixture-backed Gold PR) with provenance rules.
- [x] `CORE-04`: `skills/_template/` starter package containing skeleton `SKILL.md`, `scripts/detect.py`, `scripts/verify.py`, `references/breaking-changes.md`, and `references/gotchas.md`.

### Validator & Test Infrastructure (`VAL`)
- [x] `VAL-01`: `scripts/validate_skills.py` (Python 3 stdlib) validates all skills under `skills/<ecosystem>/<skill-name>/` (skipping `_template/` or optionally validating it via flag).
- [x] `VAL-02`: Validates `SKILL.md` YAML frontmatter without external YAML libraries: required `name`, `description`; optional `license`, `compatibility`, `metadata` (`from_version`, `to_version`, `ecosystem`, `last_verified`, `risk_level`).
- [x] `VAL-03`: Enforces `name` matches folder name, kebab-case (`^[a-z0-9]+(-[a-z0-9]+)*$`), <= 64 chars; `description` <= 1024 chars and non-empty.
- [x] `VAL-04`: Enforces `SKILL.md` line budget (<= 200 lines), checks all required 4-phase headings exist (`Preflight`, `Codemod`, `Checklist`/`Manual`, `Verify`/`Verification`), and verifies relative file links resolve.
- [x] `VAL-05`: Syntax-checks all Python scripts in `scripts/` (in-memory `ast.parse` + `compile`, no `__pycache__` writes) and verifies required `references/` files exist.
- [x] `VAL-06`: Unit test suite (`tests/test_validate_skills.py`) built with `unittest` covering valid skills, missing frontmatter, mismatched names, broken links, oversized `SKILL.md`, and syntax errors in scripts.

### Starter Migration Skills (`SKILL`)
- [x] `SKILL-01`: `skills/python/pydantic-v1-to-v2/` complete with `SKILL.md`, `scripts/detect.py`, `scripts/verify.py`, `references/breaking-changes.md`, and `references/gotchas.md`.
- [x] `SKILL-02`: `pydantic-v1-to-v2` detects and verifies key breaking changes: `@validator` → `@field_validator`, `@root_validator` → `@model_validator`, `.dict()` → `.model_dump()`, `.json()` → `.model_dump_json()`, `.parse_obj()` → `.model_validate()`, `class Config:` → `model_config = ConfigDict(...)`, `from pydantic import BaseSettings` → `pydantic_settings`.
- [x] `SKILL-03`: `fixtures/pydantic-v1-to-v2/` contains `before/` (uses deprecated v1 APIs) and `expected/` (clean v2 equivalents), with automated tests proving `detect.py` flags `before/` (exit non-zero) and `verify.py` passes `expected/` (exit zero) and fails `before/` (exit non-zero).
- [x] `SKILL-04`: `skills/js/react-18-to-19/` complete with `SKILL.md`, `scripts/detect.py`, `scripts/verify.py`, `references/breaking-changes.md`, and `references/gotchas.md`.
- [ ] `SKILL-05`: `react-18-to-19` detects and verifies key breaking changes: `ReactDOM.render` / `hydrate` / `unmountComponentAtNode` / `findDOMNode`, `forwardRef` deprecation note, `defaultProps` on function components, `propTypes`, legacy `contextTypes`/`childContextTypes`, string refs, `react-test-renderer`, and `useFormState` → `useActionState` (`react-dom` → `react`). *(Pending string refs rule — Issue #15.)*
- [x] `SKILL-06`: `fixtures/react-18-to-19/` contains `before/` and `expected/`, with automated tests proving `detect.py` flags `before/` and `verify.py` passes `expected/` and fails `before/`.

### CI & GitHub Community (`CI`)
- [x] `CI-01`: `.github/workflows/validate.yml` runs `python scripts/validate_skills.py` and `python -m unittest discover -s tests -v` on Python 3.10 and 3.12 on push/PR with least-privilege `permissions: contents: read` (`Project-docs/Security.md`).
- [x] `CI-02`: `.github/ISSUE_TEMPLATE/` templates for `request-migration.yml` and `report-gotcha.yml`, plus `.github/pull_request_template.md`.

### Security & Contract Compliance (`SEC` — aligned with `Project-docs/API.md`, `Database.md`, `Security.md`)
- [ ] `SEC-01`: `detect.py` and `verify.py` are strictly read-only, offline, stdlib-only, handle UTF-8 with `errors="ignore"`, and emit JSON matching `Project-docs/Database.md` §3 (`skill`, `target`, `summary`, `findings[]` with POSIX-relative `file`, `line`, `rule_id`, `severity`, `message`, `replacement`, `snippet`). *(Pending symlink/unreadable-file hardening — Issue #19.)*
- [x] `SEC-02`: Every `SKILL.md` warns agents/users to work on a new Git branch (`git checkout -b chore/migrate-...`) before running codemods.
- [ ] `SEC-03`: Each skill directory is self-contained with zero cross-directory imports (`Project-docs/Architecture.md`). *(Pending automated AST check & `verify.py` import isolation — Issues #20 and #50.)*

## Future Requirements (Post-MVP)

- `FUT-01`: `js/tailwind-v3-to-v4` migration skill + fixtures.
- `FUT-02`: `js/nextjs-14-to-16` migration skill + fixtures (wrapping `npx @next/codemod`).
- `FUT-03`: `python/langchain-to-langgraph` migration skill + fixtures.
- `FUT-04`: `skills/contribute-migration/` meta-skill allowing an AI agent to draft a PR from a migration it just performed.
- `FUT-05`: Optional AST-aware engines (`ast-grep`, `GritQL`, `libcst`) alongside stdlib scanners for zero-false-positive detection (`--engine` flag per `Project-docs/API.md`).
- `FUT-06`: Agent evaluation / benchmark harness comparing raw LLM migration vs LLM + `agent-migrations` skill on success rate and residual deprecated APIs.
- `FUT-07`: Registry distribution & discovery (`skills.sh` listing, machine-readable `catalog.json` per `Project-docs/Database.md` §4, optional GitHub Pages searchable index per `Project-docs/UIUX.md` §5).
- `FUT-08`: Enterprise / monorepo features (multi-step upgrade paths e.g. `v1 → v2 → v3`, dry-run codemod diffs via `codemod.py --dry-run`, Renovate/Dependabot webhook integration).
- `FUT-09`: Automated static AST security check in `validate_skills.py` flagging forbidden imports (`urllib`, `http`, `socket`, `subprocess`, `eval`, `exec`) inside skill scripts (`Project-docs/Security.md` §5).
