# Project State — agent-migrations

## Current Position
- **Milestone:** v0.2 Hardening & Ecosystem Expansion (Phase 6 complete)
- **Stage:** Published on GitHub; cross-OS CI active on `develop` and `main` via `scripts/ci_check.py --clean-tree`
- **Active Phase:** Moving to **Phase 5 — High-Demand Migrations Pack** (**#7** `tailwind-v3-to-v4`, **#9** `langchain-to-langgraph`)

## Recently Shipped (v0.1.x – Phase 6)
- Static AST security check (`_check_script_safety`) in `scripts/validate_skills.py` (**#5**)
- Cross-directory import self-containment check (`_check_self_containment`) in `scripts/validate_skills.py` (**#50**)
- Git branch safety reminder check in `SKILL.md` (**#22** / #81)
- Unified `--format json|text` mode across `detect.py` and `verify.py` (**#27**)
- `--severity` filter and `--quiet` mode across `detect.py` and `verify.py` (**#52** / #78)
- Per-rule fixture coverage check for `error`-severity rules in `tests/test_skills_fixtures.py` (**#57** / #80)
- Rule metadata unit tests in `tests/test_rule_metadata.py` (**#51** / PR #60)
- Comment/docstring/HTTP `.json()` false-positive fixes (**#3** / PRs #91, #92)
- Reproducible catalog generator `scripts/build_catalog.py` (**#6** / PR #87)
- Skill scaffolder `scripts/new_skill.py` (**#48** / PR #88)
- Scheduled external link check workflow (**#49** / PR #89)
- SHA-pinned GitHub Actions + Windows/macOS CI matrix (**#25** / PR #94)
- Root `CHANGELOG.md` + `.github/workflows/release.yml` (**#56**)
- `skills/contribute-migration/SKILL.md` meta-skill (**#10**)
- Troubleshooting & FAQ sections added to `README.md` and `CONTRIBUTING.md` (**#54** / #79)
- Canonical scanner JSON schema documented in `docs/scanner-schema.md` (**#83**)

## Key Context
- Workspace: `d:\OpenSource\Migration Skill` (Git initialized; remote `https://github.com/AJambla/agent-migrations.git`)
- Branches: `main` (releases), `develop` (active PR target / integration branch)
- Environment: Windows, `git 2.53.0`, `Python 3.14.2`
- Decisions locked: `agent-migrations`, MIT license, Python 3 stdlib validator/scripts, starter skills `python/pydantic-v1-to-v2` and `js/react-18-to-19`.

## Artifacts
- Project Docs: `Project-docs/` (`PRD.md`, `Feature.md`, `UIUX.md`, `Techstack.md`, `Database.md`, `API.md`, `Architecture.md`, `Security.md`)
- Canonical Scanner Schema: `docs/scanner-schema.md`
- Spec: `docs/superpowers/specs/2026-12-21-agent-migrations-mvp-design.md`
- Plan: `docs/superpowers/plans/2026-12-21-agent-migrations-mvp.md`
- GSD Roadmap: `Project-docs/.planning/ROADMAP.md`
- GSD Requirements: `Project-docs/.planning/REQUIREMENTS.md`
