# Roadmap — agent-migrations

## Milestone 1: v0.1 Working MVP (Shipped — `v0.1.0`)

| Phase | Name | Goal | Deliverables | Status |
| :--- | :--- | :--- | :--- | :--- |
| **1** | **Repo Foundation & Spec** | Initialize git, governance docs, `AGENTS.md`, `CONTRIBUTING.md`, MIT `LICENSE`, and skill template | `README.md`, `AGENTS.md`, `CONTRIBUTING.md`, `LICENSE`, `.gitignore`, `skills/_template/` | Done |
| **2** | **Skill Validator & CI Tests** | Zero-dependency Python validator enforcing `agentskills.io` frontmatter, 4-phase structure, link integrity, and script syntax | `scripts/validate_skills.py`, `tests/test_validate_skills.py` | Done |
| **3** | **Starter Migration Skills** | Ship 2 industry-grade, fixture-tested migration playbooks (one Python, one JS/TS) | `skills/python/pydantic-v1-to-v2/`, `skills/js/react-18-to-19/`, `fixtures/*`, `tests/test_skills_fixtures.py` | Done |
| **4** | **GitHub Actions & Community** | Automated validation CI, issue/PR templates, final verification pass | `.github/workflows/validate.yml`, `.github/ISSUE_TEMPLATE/*`, `.github/pull_request_template.md` | Done |

## Shipped Hardening (v0.1.x – v0.2.0)

| Item | Deliverable | Status |
| :--- | :--- | :--- |
| Static AST security check (**#5**) | `_check_script_safety` in `scripts/validate_skills.py` | Done |
| Skill self-containment check (**#50**) | `_check_self_containment` in `scripts/validate_skills.py` | Done |
| Git branch safety check (**#22**) | New-branch reminder check in `scripts/validate_skills.py` | Done |
| Unified `--format json\|text` mode (**#27**) | Supported across `detect.py` and `verify.py` (with `--json` alias) | Done |
| `--severity` filter & `--quiet` mode (**#52**) | Supported across `detect.py` and `verify.py` | Done |
| Per-rule fixture coverage (**#57**) | Enforced for `error`-severity rules in `tests/test_skills_fixtures.py` | Done |
| Rule metadata unit tests (PR **#60** / **#51**) | `tests/test_rule_metadata.py` (review remaining scope for **#51**) | Partial / Review |
| SHA-pinned GitHub Actions (**#25**) | Pinned SHAs enforced by `scripts/check_repo.py` *(Windows/macOS CI matrix still open)* | Partial |
| Root `CHANGELOG.md` (**#56**) | Added with Keep a Changelog format *(release workflow still open)* | Partial |
| Single-command CI gate | `scripts/ci_check.py --clean-tree` and `scripts/check_repo.py` | Done |
| Troubleshooting & FAQ (**#54**) | Added to `README.md` and `CONTRIBUTING.md` | Done |
| Canonical scanner JSON schema (**#83**) | `docs/scanner-schema.md` linked from `CONTRIBUTING.md`, `Project-docs/API.md`, and `Project-docs/Database.md` | Done |

## Milestone 2: Ecosystem Expansion (v0.2)

- **Phase 5 — High-Demand Migrations Pack:**
  - `js/tailwind-v3-to-v4` (**#7**) — CSS-first `@theme` migration, config conversion, deprecated utilities
  - `js/nextjs-14-to-16` (**#8**) — async `params`/`searchParams`/`cookies`/`headers`, `proxy`/middleware shifts, official `@next/codemod` wrapper
  - `python/langchain-to-langgraph` (**#9**) — replacing legacy `AgentExecutor`/chains with `StateGraph`, checkpointers, streaming
- **Phase 6 — AI-Native Contribution Loop & Tooling:**
  - `skills/contribute-migration/` meta-skill (**#10**) so coding agents can auto-package gotchas from a real session into a compliant PR.
  - Automated `catalog.json` index generator (**#6**) matching `Project-docs/Database.md` §4.
  - `scripts/new_skill.py` CLI scaffolder from `skills/_template` (**#48**).
  - Scheduled CI workflow to check external upstream doc links (**#49**).
  - Release workflow for `develop` → `main` promotions (**#56**).
  - Windows/macOS CI matrix in `.github/workflows/validate.yml` (**#25**).

## Milestone 3: AST Precision & Benchmarks (v0.3)

- **Phase 7 — AST-Aware Detection & Codemod Recipes:**
  - Reduce regex false positives in comments, docstrings, and non-Pydantic `.json()` (**#3**).
  - Optional `scripts/codemod.py --dry-run` wrapper contract (**#26**).
  - Optional `ast-grep` / `GritQL` rule pack for `js/react-18-to-19` (**#28**) and `libcst` engine for `python/pydantic-v1-to-v2` (**#29**).
  - Multi-hop upgrade graph (**#30**) chaining `nextjs-13-to-14` (**#38**) → `14-to-15` (**#39**) → `15-to-16` (**#40**).
  - New language slot: `go/go-1-21-to-1-24` (**#47**), plus JS/TS & Python backlog (**#41–#46**).
- **Phase 8 — Evaluation Harness & Distribution:**
  - Benchmark suite measuring pass rate, token cost, and leftover deprecated APIs (**#31**).
  - Lightweight searchable GitHub Pages browser generated from `catalog.json` (**#32**).
  - Publish to `skills.sh` directory and Renovate/Dependabot suggestion Action (**#33**).
