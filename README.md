<div align="center">
  <img src="./assets/logo.svg" alt="agent-migrations — Executable Migration & Upgrade Playbook Skills Logo" width="108" height="108" />
  <h1>agent-migrations</h1>
  <p><strong>Executable Migration &amp; Upgrade Playbook Skills for AI Coding Agents</strong></p>
  <p>A zero-dependency Python 3.10+ library of fixture-verified Agent Skills (<code>agentskills.io</code>) that scan repositories for deprecated APIs, orchestrate official ecosystem codemods, surface version-pinned breaking changes and gotchas, and enforce a hard verification gate across major framework upgrades.</p>
  <p>
    <a href="https://github.com/AJambla/agent-migrations"><img src="https://img.shields.io/badge/Python-3.10%2B%20(stdlib%20only)-3776AB?logo=python&logoColor=white" alt="Python 3.10+" /></a>
    <a href="https://agentskills.io"><img src="https://img.shields.io/badge/Agent%20Skills-SKILL.md%20Spec-818CF8" alt="Agent Skills Spec" /></a>
    <a href="https://github.com/AJambla/agent-migrations/actions/workflows/validate.yml"><img src="https://github.com/AJambla/agent-migrations/actions/workflows/validate.yml/badge.svg" alt="CI" /></a>
    <a href="LICENSE"><img src="https://img.shields.io/badge/License-MIT-blue" alt="MIT License" /></a>
  </p>
</div>

---

## Problem Addressed

Generic coding agents asked to upgrade a repository across a major version often:
1. Emit **deprecated APIs** from stale training data (e.g., Pydantic v1 `@validator`, React 18 `ReactDOM.render`).
2. Leave **half-migrations** behind — patching the first compiler error while helper modules, configs, and tests remain on legacy syntax.
3. Miss **silent runtime breakages** that compile or import cleanly and fail later in production or integration tests.
4. Waste tokens hand-rewriting mechanical changes that official ecosystem codemods already handle reliably.

`agent-migrations` provides self-contained, read-only `detect.py` and `verify.py` scanners, official codemod orchestration, concise version-pinned reference checklists, and fixture-backed CI tests.

---

## Migration Contract

Every skill follows a strict **4-phase contract** on a new Git branch (`git checkout -b chore/migrate-<pkg>-v<to>`):

| Phase | Scope | Action |
| :--- | :--- | :--- |
| **1. Detect** | Preflight scan (read-only) | Run `scripts/detect.py` to list every affected file, line, and deprecated API before editing |
| **2. Codemod** | Mechanical rewrites | Run the official ecosystem codemod (e.g., `bump-pydantic`, `react/19/migration-recipe`) first |
| **3. Semantic pass** | Remaining findings & edge cases | Read `references/breaking-changes.md` and `references/gotchas.md` only for patterns that appear |
| **4. Verify** | Hard completion gate | Run `scripts/verify.py` (must exit `0` with zero `error` findings) plus repo tests/typecheck/build |

---

## Available Skills

| Skill | Ecosystem | Upgrade Path | Official Codemod | Risk | Fixtures |
| :--- | :--- | :--- | :--- | :--- | :--- |
| [`pydantic-v1-to-v2`](skills/python/pydantic-v1-to-v2/SKILL.md) | `python` | `1.x` → `2.x` | `bump-pydantic` | `medium` | Verified |
| [`langchain-to-langgraph`](skills/python/langchain-to-langgraph/SKILL.md) | `python` | `langchain-0.x` → `langgraph-0.x-1.x` | Manual (`StateGraph` / `create_agent`) | `high` | Verified |
| [`react-18-to-19`](skills/js/react-18-to-19/SKILL.md) | `js` | `18.x` → `19.x` | `react/19/migration-recipe` | `medium` | Verified |
| [`tailwind-v3-to-v4`](skills/js/tailwind-v3-to-v4/SKILL.md) | `js` | `3.x` → `4.x` | `@tailwindcss/upgrade` | `medium` | Verified |

---

## How to Use

### 1. Clone

```bash
git clone https://github.com/AJambla/agent-migrations.git
```

### 2. Install via `npx skills`

Each skill follows the open [`agentskills.io`](https://agentskills.io) `SKILL.md` standard and stays **completely self-contained** (zero cross-directory imports), so installing a single folder copies everything it needs:

```bash
# List available skills
npx skills add AJambla/agent-migrations --list

# Install a specific migration skill
npx skills add AJambla/agent-migrations --skill pydantic-v1-to-v2
npx skills add AJambla/agent-migrations --skill langchain-to-langgraph
npx skills add AJambla/agent-migrations --skill react-18-to-19
npx skills add AJambla/agent-migrations --skill tailwind-v3-to-v4
```

### 3. Run the Scripts Directly

```bash
# Validate all skills and run fixture tests locally
python scripts/validate_skills.py
python -m unittest discover -s tests -v

# Scan a target repository (plain text or machine-readable --json)
python skills/python/pydantic-v1-to-v2/scripts/detect.py /path/to/repo
python skills/python/pydantic-v1-to-v2/scripts/detect.py /path/to/repo --json

# Verify after migrating (exit 0 = zero error-severity findings remain)
python skills/python/pydantic-v1-to-v2/scripts/verify.py /path/to/repo

# Recommend matching skills from package.json, Python dependency manifests, and go.mod
python scripts/detect_stack.py /path/to/repo
python scripts/detect_stack.py /path/to/repo --format json
```

Exit code contract for every skill scanner:
- **`detect.py`:** `0` clean (no findings), `1` findings present (`error` or `warning`), `2` invalid or missing target path.
- **`verify.py`:** `0` pass (zero `error` findings; advisory `warning`s allowed), `1` errors remain, `2` invalid or missing target path.

Both scripts are strictly read-only, offline, Python 3.10+ stdlib only, and free of `subprocess`, `urllib`, `http`, `socket`, `eval`, `exec`, and `shutil.rmtree`. They automatically ignore `.git`, `node_modules`, `.venv`, `venv`, `__pycache__`, `dist`, `build`, and `.next`.

---

## Agent Support

Skills use standard `SKILL.md` YAML frontmatter with progressive disclosure (agents read only `name` and `description` during discovery, load `SKILL.md` `<= 200` lines on activation, and read `references/*.md` on demand):

| Agent | Format | Installed Via |
| :--- | :--- | :--- |
| **Claude Code** | `SKILL.md` (`agentskills.io`) | `npx skills add AJambla/agent-migrations --skill <name>` |
| **Cursor** | `SKILL.md` (`agentskills.io`) | `npx skills add AJambla/agent-migrations --skill <name>` |
| **Codex CLI** | `SKILL.md` (`agentskills.io`) | `npx skills add AJambla/agent-migrations --skill <name>` |
| **Gemini CLI** | `SKILL.md` (`agentskills.io`) | `npx skills add AJambla/agent-migrations --skill <name>` |
| **GitHub Copilot** | `SKILL.md` (`agentskills.io`) | `npx skills add AJambla/agent-migrations --skill <name>` |
| **Windsurf** | `SKILL.md` (`agentskills.io`) | `npx skills add AJambla/agent-migrations --skill <name>` |
| **Antigravity** | `SKILL.md` (`agentskills.io`) | `npx skills add AJambla/agent-migrations --skill <name>` |

---

## Skill Structure

```text
skills/<ecosystem>/<skill-name>/
├── SKILL.md                    # YAML frontmatter + 4-phase playbook (<= 200 lines)
├── scripts/
│   ├── detect.py               # Read-only preflight scanner (stdlib only, --json)
│   └── verify.py               # Read-only verification gate (stdlib only, --json)
└── references/
    ├── breaking-changes.md     # Version-pinned Old API -> New API mapping table
    └── gotchas.md              # High-frequency traps with Before/After fixes & official links
```

Every breaking change and gotcha **must** cite an exact version range and an official upstream documentation or changelog link.

---

## Validation & Status

- **Automated CI checks:** `.github/workflows/validate.yml` runs `python -B scripts/ci_check.py --clean-tree` across Ubuntu (Python 3.10, 3.12) and Windows (Python 3.12), covering `scripts/validate_skills.py --include-template`, `scripts/check_repo.py`, `scripts/build_catalog.py` JSON validation, the `unittest` suite, and clean-tree verification. `.github/workflows/validate-macos.yml` runs the same gate on macOS (Python 3.12) on a weekly schedule.
- **Fixture verification:** Every shipped skill includes `fixtures/<skill>/before/` and `fixtures/<skill>/expected/` proving `detect.py before/` exits `1` (valid `--json` matching [docs/scanner-schema.md](docs/scanner-schema.md)), every `error`-severity rule is exercised by `before/`, `verify.py before/` exits `1`, and `verify.py expected/` exits `0`.
- **Latest release:** `v0.3.2` (including `scripts/detect_stack.py`) — see [CHANGELOG.md](CHANGELOG.md) for release notes, [docs/agent-prompts.md](docs/agent-prompts.md) for copy-paste agent prompts, and [`skills/contribute-migration/SKILL.md`](skills/contribute-migration/SKILL.md) for agent-assisted contributions.
- **Planned next (`v0.4.0+`):** `python/langchain-to-langgraph`, benchmark harness, GitHub Pages catalog browser, AST-aware rule packs (`ast-grep` / `GritQL` / `libcst`), and multi-hop upgrade graphs. See [ROADMAP.md](Project-docs/.planning/ROADMAP.md).

---

## Contributing

Fork the repository, branch from **`develop`**, and open all pull requests against **`develop`** (not `main`; `main` is updated from `develop` on major releases). AI coding agents can use the [`contribute-migration`](skills/contribute-migration/SKILL.md) meta-skill to package verified findings into a compliant PR. Run `python scripts/validate_skills.py` and `python -m unittest discover -s tests -v` locally before pushing, and see [CONTRIBUTING.md](CONTRIBUTING.md) and [AGENTS.md](AGENTS.md) for the full checklist and contribution tiers.

---

## Troubleshooting & FAQ

- **Scanner exit codes (`0`, `1`, `2`):**
  - `0`: clean — no findings for `detect.py`, or zero `error`-severity findings for `verify.py` (advisory `warning` findings are allowed by `verify.py`).
  - `1`: findings remain — review the reported `rule_id`, line, and `replacement` suggestion (or pass `--format json` for structured output).
  - `2`: target directory does not exist or could not be accessed.
- **Windows PowerShell 5.1 notes:** Use `;` instead of `&&` when chaining commands, and pass UTF-8 encoding (`-Encoding UTF8`) when redirecting or writing files.
- **Installing a single skill:** `npx skills add <owner>/agent-migrations --skill <skill-name>` copies only that self-contained skill folder (`SKILL.md`, `references/`, `scripts/`).
- **Testing locally before opening a PR against `develop`:** Run `python -B scripts/ci_check.py --clean-tree` (or `python scripts/validate_skills.py --include-template` and `python -m unittest discover -s tests -v`).

---

## License

MIT License — see [LICENSE](LICENSE).
