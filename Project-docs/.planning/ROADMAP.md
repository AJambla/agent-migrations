# Roadmap — agent-migrations

## Milestone 1: v0.1 Working MVP (Current)

| Phase | Name | Goal | Deliverables | Status |
| :--- | :--- | :--- | :--- | :--- |
| **1** | **Repo Foundation & Spec** | Initialize git, governance docs, `AGENTS.md`, `CONTRIBUTING.md`, MIT `LICENSE`, and skill template | `README.md`, `AGENTS.md`, `CONTRIBUTING.md`, `LICENSE`, `.gitignore`, `skills/_template/` | Pending |
| **2** | **Skill Validator & CI Tests** | Zero-dependency Python validator enforcing `agentskills.io` frontmatter, 4-phase structure, link integrity, and script syntax | `scripts/validate_skills.py`, `tests/test_validate_skills.py` | Pending |
| **3** | **Starter Migration Skills** | Ship 2 industry-grade, fixture-tested migration playbooks (one Python, one JS/TS) | `skills/python/pydantic-v1-to-v2/`, `skills/js/react-18-to-19/`, `fixtures/*`, `tests/test_skills_fixtures.py` | Pending |
| **4** | **GitHub Actions & Community** | Automated validation CI, issue/PR templates, final verification pass | `.github/workflows/validate.yml`, `.github/ISSUE_TEMPLATE/*`, `.github/pull_request_template.md` | Pending |

## Milestone 2: Ecosystem Expansion (v0.2)

- **Phase 5 — High-Demand Migrations Pack:**
  - `js/tailwind-v3-to-v4` (CSS-first `@theme` migration, config conversion, deprecated utilities)
  - `js/nextjs-14-to-16` (async `params`/`searchParams`/`cookies`/`headers`, `proxy`/middleware shifts, official `@next/codemod` wrapper)
  - `python/langchain-to-langgraph` (replacing legacy `AgentExecutor`/chains with `StateGraph`, checkpointers, streaming)
- **Phase 6 — AI-Native Contribution Loop & Security Hardening:**
  - `skills/contribute-migration/` meta-skill so coding agents can auto-package gotchas from a real session into a compliant PR.
  - Automated `catalog.json` index generator matching `Project-docs/Database.md` §4.
  - Static AST security check in `scripts/validate_skills.py` flagging forbidden imports inside skill scripts (`Project-docs/Security.md` §5).

## Milestone 3: AST Precision & Benchmarks (v0.3)

- **Phase 7 — AST-Aware Detection & Codemod Recipes:**
  - Optional `ast-grep` / `GritQL` / `libcst` rule packs per skill to eliminate regex false positives inside comments and strings.
  - Unified JSON output mode (`--format json`) for `detect.py` and `verify.py` so agents consume structured findings directly.
  - Multi-hop upgrade graph (chaining `nextjs-13-to-14` → `14-to-15` → `15-to-16`).
- **Phase 8 — Evaluation Harness & Distribution:**
  - Benchmark suite measuring pass rate, token cost, and leftover deprecated APIs (raw agent vs agent + `agent-migrations`).
  - Publish to `skills.sh` directory and add a lightweight static GitHub Pages browser generated from `catalog.json`.
  - GitHub Action / Renovate bot integration to auto-suggest matching migration skills on major dependency bump PRs.
