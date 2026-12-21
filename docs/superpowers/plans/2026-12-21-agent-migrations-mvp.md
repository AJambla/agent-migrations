# agent-migrations v0.1 MVP Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build a working, CI-validated v0.1 MVP of `agent-migrations` containing repo governance, a zero-dependency Python skill validator, a contributor template, and two fixture-tested starter migration skills (`pydantic-v1-to-v2` and `react-18-to-19`).

**Architecture:** All skills follow the `agentskills.io` `SKILL.md` open standard with a strict 4-phase contract (`Detect → Codemod → Manual Checklist → Verify`). Validation and skill scripts use Python 3 stdlib only, tested via `unittest` and minimal `before/`/`expected/` fixture repositories.

**Tech Stack:** Python 3.10+ stdlib (`argparse`, `pathlib`, `re`, `json`, `py_compile`, `unittest`), Markdown (`SKILL.md`, `AGENTS.md`), GitHub Actions YAML.

**Spec:** `docs/superpowers/specs/2026-12-21-agent-migrations-mvp-design.md`
**Project Docs:** `Project-docs/` (`PRD.md`, `Feature.md`, `UIUX.md`, `Techstack.md`, `Database.md`, `API.md`, `Architecture.md`, `Security.md`)

## Global Constraints

- Zero external dependencies for `scripts/validate_skills.py`, `detect.py`, `verify.py`, and tests (Python 3 stdlib only).
- Repository name: `agent-migrations`, License: `MIT`.
- Skill portability (`Project-docs/Architecture.md`): every skill folder (`skills/<eco>/<name>/`) is self-contained with zero cross-directory imports.
- Every `SKILL.md` must be <= 200 lines, advise creating a clean Git branch before running codemods (`Project-docs/Security.md`), and contain YAML frontmatter matching `agentskills.io` plus `metadata.{ecosystem,from_version,to_version,risk_level,last_verified}`.
- Scanner safety (`Project-docs/Security.md`): `detect.py` and `verify.py` must be strictly read-only, offline, handle UTF-8 with `errors="ignore"`, and use no `subprocess`/`urllib`/`http`/`socket`/`eval`/`exec`/`shutil.rmtree`.
- JSON output contract (`Project-docs/Database.md` §3): `--json` emits `{skill, target, summary: {files_scanned, files_with_findings, errors, warnings}, findings: [{file, line, rule_id, severity, message, replacement, snippet}]}` to `stdout` with POSIX-relative `file` paths.
- Human CLI output (`Project-docs/UIUX.md` §3): `[RULE-ID] ERROR|WARN  path:line — message` + `Summary: X error(s), Y warning(s) across Z file(s).`
- `detect.py` exits `0` (clean), `1` (findings present), `2` (invalid target on `stderr`).
- `verify.py` exits `0` (zero `error`-severity findings), `1` (one or more `error`-severity findings), `2` (invalid target on `stderr`).
- CI workflow (`Project-docs/Security.md` §5): `.github/workflows/validate.yml` sets `permissions: contents: read`.
- Must work on Windows and POSIX (use `pathlib.Path`, UTF-8 encoding, no POSIX-only shell assumptions in Python).

## Review Focus

1. **Quoted/nested frontmatter edge cases:** `parse_frontmatter` must handle values containing colons (e.g., URLs or `"2.x"`), single/double quotes, and blank lines without crashing or silently dropping keys.
2. **Skill name mismatch or invalid kebab-case:** `validate_skill` must reject `SKILL.md` where `name` differs from the folder name or contains uppercase/underscores.
3. **Warning vs error gating in `verify.py`:** Files with only `warning`-severity patterns (e.g., `forwardRef(` in React 19, `orm_mode` comments) must NOT cause `verify.py` to fail with exit code `1`—only `error`-severity findings gate completion.
4. **Ignored directories and non-matching extensions:** `detect.py` / `verify.py` must skip `.git`, `node_modules`, `.venv`, `__pycache__`, `dist`, `build`, `.next` and only scan relevant source files (`.py` for Pydantic, `.js/.jsx/.ts/.tsx/.mjs/.cjs` for React).
5. **Invalid target path:** Both `detect.py` and `verify.py` must exit `2` with a clear stderr message when passed a non-existent path.

---

### Task 1: Initialize Repository & Governance Docs

**Files:**
- Create: `LICENSE`
- Create: `.gitignore`
- Create: `README.md`
- Create: `AGENTS.md`
- Create: `CONTRIBUTING.md`

**Interfaces:**
- Produces: Git repository root with MIT license, user-facing README documenting `npx skills add <owner>/agent-migrations`, AI-agent contributor instructions in `AGENTS.md`, and 3-tier contribution guide in `CONTRIBUTING.md`.

- [ ] **Step 1: Initialize git repo**
  Run: `git init`
  Expected: Initialized empty Git repository in `d:/OpenSource/Migration Skill/.git/`.
- [ ] **Step 2: Create `LICENSE` (MIT), `.gitignore`, `README.md`, `AGENTS.md`, and `CONTRIBUTING.md`**
  Include the 4-phase workflow diagram, starter skills table (`pydantic-v1-to-v2`, `react-18-to-19`), future roadmap summary, and 3 contribution tiers (Gotcha-only, New Skill, Fixture-backed Gold).
- [ ] **Step 3: Verify files exist**
  Run: `Test-Path LICENSE, .gitignore, README.md, AGENTS.md, CONTRIBUTING.md`
  Expected: Five `True` lines.
- [ ] **Step 4: Commit**
  ```bash
  git add LICENSE .gitignore README.md AGENTS.md CONTRIBUTING.md Project-docs docs
  git commit -m "chore: initialize agent-migrations repo, governance docs, and plans"
  ```

---

### Task 2: Build Zero-Dependency Skill Validator & Unit Tests (TDD)

**Files:**
- Create: `scripts/validate_skills.py`
- Test: `tests/test_validate_skills.py`

**Interfaces:**
- Produces:
  - `parse_frontmatter(text: str) -> tuple[dict[str, object], str]`
  - `validate_skill(skill_dir: Path) -> list[str]`
  - `validate_repo(skills_root: Path, include_template: bool = False) -> list[str]`
  - CLI: `python scripts/validate_skills.py [--skills-dir skills] [--include-template]` -> exit `0` or `1`.

- [ ] **Step 1: Write failing unit tests in `tests/test_validate_skills.py`**
  Test cases covering:
  - Valid skill passes with `[]`
  - Missing frontmatter fails
  - Frontmatter with colons/quotes/nested `metadata` parses accurately
  - `name` mismatch or non-kebab-case fails
  - `SKILL.md` exceeding 200 lines fails
  - Broken relative markdown link fails
  - Missing required script/reference file or Python syntax error fails
  - `_template` skipped by default and checked when `include_template=True`
- [ ] **Step 2: Run tests to verify failure**
  Run: `python -m unittest tests/test_validate_skills.py -v`
  Expected: FAIL (`ModuleNotFoundError` for `scripts.validate_skills`).
- [ ] **Step 3: Implement `scripts/validate_skills.py`**
  Zero-dependency stdlib implementation matching spec Section 4.
- [ ] **Step 4: Run tests to verify pass**
  Run: `python -m unittest tests/test_validate_skills.py -v`
  Expected: All tests PASS (`OK`).
- [ ] **Step 5: Commit**
  ```bash
  git add scripts/validate_skills.py tests/test_validate_skills.py
  git commit -m "feat: add zero-dependency skill validator with unit tests"
  ```

---

### Task 3: Create Contributor Skill Template (`skills/_template/`)

**Files:**
- Create: `skills/_template/SKILL.md`
- Create: `skills/_template/scripts/detect.py`
- Create: `skills/_template/scripts/verify.py`
- Create: `skills/_template/references/breaking-changes.md`
- Create: `skills/_template/references/gotchas.md`

**Interfaces:**
- Consumes: `scripts/validate_skills.py`
- Produces: Reusable copy-paste template conforming to the 4-phase skill contract.

- [ ] **Step 1: Create all 5 template files**
  Use placeholder metadata values (`name: _template` noted as rename-on-copy; clean `detect.py` / `verify.py` skeletons with `--json` and exit codes `0`/`1`/`2`).
- [ ] **Step 2: Validate template structure**
  Run: `python scripts/validate_skills.py --include-template`
  Expected: Only expected check or clean pass (document `_template` name exception if needed; best: keep `_template` folder and skip name-kebab check ONLY when `skill_dir.name == "_template"`? Better yet: name it `example-migration` inside frontmatter? No, spec enforces `name == folder.name`, so have `validate_skills.py` validate everything inside `_template` cleanly with a clear comment, or verify via direct unit check!).
- [ ] **Step 3: Commit**
  ```bash
  git add skills/_template
  git commit -m "feat: add copy-paste migration skill template"
  ```

---

### Task 4: Implement `skills/python/pydantic-v1-to-v2` + Fixtures

**Files:**
- Create: `skills/python/pydantic-v1-to-v2/SKILL.md`
- Create: `skills/python/pydantic-v1-to-v2/scripts/detect.py`
- Create: `skills/python/pydantic-v1-to-v2/scripts/verify.py`
- Create: `skills/python/pydantic-v1-to-v2/references/breaking-changes.md`
- Create: `skills/python/pydantic-v1-to-v2/references/gotchas.md`
- Create: `fixtures/pydantic-v1-to-v2/before/app_models.py`
- Create: `fixtures/pydantic-v1-to-v2/expected/app_models.py`

**Interfaces:**
- Consumes: Spec Sections 3 & 5.1.
- Produces: Full executable Pydantic v1 → v2 migration skill implementing rules `PYD-001` through `PYD-010` with `--json` support, ignored dirs, and exit codes `0`/`1`/`2`.

- [ ] **Step 1: Author `SKILL.md`, `references/breaking-changes.md`, and `references/gotchas.md`**
  Include official `bump-pydantic` command, exact Before/After code snippets, and links to official Pydantic v2 migration guide.
- [ ] **Step 2: Author `scripts/detect.py` and `scripts/verify.py`**
  Share rule definitions cleanly (define in `detect.py` and import or keep self-contained so the skill folder stays portable when copied by `npx skills add`). **Keep each script self-contained or import only sibling module carefully**—best practice for `npx skills`: `verify.py` imports `detect` from its own directory using `Path(__file__).resolve().parent` or keeps rules inline with zero external deps!
- [ ] **Step 3: Author `fixtures/pydantic-v1-to-v2/before/app_models.py` and `expected/app_models.py`**
  `before/` uses `@validator`, `@root_validator`, `class Config:`, `orm_mode = True`, `from pydantic import BaseSettings`, `.dict()`, `.json()`, `.parse_obj()`. `expected/` uses clean Pydantic v2 equivalents.
- [ ] **Step 4: Run validator & quick smoke checks**
  Run: `python scripts/validate_skills.py`
  Expected: `OK` (exit `0`).
- [ ] **Step 5: Commit**
  ```bash
  git add skills/python/pydantic-v1-to-v2 fixtures/pydantic-v1-to-v2
  git commit -m "feat(skill): add pydantic-v1-to-v2 migration skill and fixtures"
  ```

---

### Task 5: Implement `skills/js/react-18-to-19` + Fixtures & Fixture Test Suite

**Files:**
- Create: `skills/js/react-18-to-19/SKILL.md`
- Create: `skills/js/react-18-to-19/scripts/detect.py`
- Create: `skills/js/react-18-to-19/scripts/verify.py`
- Create: `skills/js/react-18-to-19/references/breaking-changes.md`
- Create: `skills/js/react-18-to-19/references/gotchas.md`
- Create: `fixtures/react-18-to-19/before/src/App.jsx`
- Create: `fixtures/react-18-to-19/expected/src/App.jsx`
- Create: `tests/test_skills_fixtures.py`

**Interfaces:**
- Consumes: Spec Sections 3 & 5.2.
- Produces: Full executable React 18 → 19 migration skill (`R19-001` through `R19-010`) + end-to-end fixture tests for **both** starter skills.

- [ ] **Step 1: Author `SKILL.md`, `references/breaking-changes.md`, and `references/gotchas.md`**
  Include official `npx codemod@latest react/19/migration-recipe` command, `types-react-codemod`, and exact Before/After snippets.
- [ ] **Step 2: Author `scripts/detect.py` and `scripts/verify.py`**
  Scan `.js`, `.jsx`, `.ts`, `.tsx`, `.mjs`, `.cjs`. Enforce `error` vs `warning` separation so warnings never falsely fail `verify.py`.
- [ ] **Step 3: Author `fixtures/react-18-to-19/before/src/App.jsx` and `expected/src/App.jsx`**
- [ ] **Step 4: Write `tests/test_skills_fixtures.py`**
  Verify for both `pydantic-v1-to-v2` and `react-18-to-19`:
  - `detect.py before/` exits `1` and returns valid JSON findings with `--json`.
  - `verify.py before/` exits `1`.
  - `verify.py expected/` exits `0`.
  - `detect.py nonexistent/` and `verify.py nonexistent/` exit `2`.
  - Warning-only file passes `verify.py` with exit `0`.
- [ ] **Step 5: Run full test suite & validator**
  Run: `python scripts/validate_skills.py && python -m unittest discover -s tests -v`
  Expected: All checks and tests PASS.
- [ ] **Step 6: Commit**
  ```bash
  git add skills/js/react-18-to-19 fixtures/react-18-to-19 tests/test_skills_fixtures.py
  git commit -m "feat(skill): add react-18-to-19 migration skill, fixtures, and tests"
  ```

---

### Task 6: Add GitHub Actions CI & Community Templates

**Files:**
- Create: `.github/workflows/validate.yml`
- Create: `.github/ISSUE_TEMPLATE/request-migration.yml`
- Create: `.github/ISSUE_TEMPLATE/report-gotcha.yml`
- Create: `.github/pull_request_template.md`

**Interfaces:**
- Produces: Automated PR/push validation workflow (Python 3.10 + 3.12 matrix) and structured issue/PR templates for humans and agents.

- [ ] **Step 1: Create `.github/workflows/validate.yml`, issue templates, and PR template**
- [ ] **Step 2: Run full end-to-end verification locally**
  Run: `python scripts/validate_skills.py; python -m unittest discover -s tests -v; git status`
  Expected: Validator exits `0`, all tests `OK`, clean commit plan.
- [ ] **Step 3: Commit**
  ```bash
  git add .github
  git commit -m "ci: add validation workflow and community issue/PR templates"
  ```
