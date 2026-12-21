# Product Requirements Document (PRD) — agent-migrations

**Product Name:** `agent-migrations`
**Version:** v0.1 MVP (with v0.2–v0.3 roadmap)
**License:** MIT
**Status:** Planning Complete — Ready for Implementation

---

## 1. Problem Statement

AI coding agents (Claude Code, Cursor, Codex, GitHub Copilot, Windsurf, Gemini CLI) excel at greenfield code generation, yet consistently fail during major framework and library upgrades:

1. **Stale Training Data Bias:** Legacy APIs dominate model training corpora, causing agents to emit deprecated syntax (e.g., Pydantic v1 `@validator`, React 18 `ReactDOM.render`, Tailwind v3 `@tailwind` directives).
2. **Silent Runtime Breakages:** Semantic changes compile cleanly on the first pass and fail later in production or integration tests.
3. **Half-Migrations (Propagation Failure):** Agents patch the first compiler error and leave helper modules, configs, and test files on old APIs.
4. **LLM-vs-Codemod Mismatch:** Asking an LLM to manually rewrite hundreds of files wastes tokens and introduces drift; pure AST codemods break on custom business logic and edge cases.

## 2. Vision & Goals

Build the open-source, cross-ecosystem standard library of **executable migration & upgrade playbook skills** that both **human developers** and **AI coding agents** can install, execute, verify, and contribute to.

### Primary Goals (v0.1 MVP)
- **Deterministic Guardrails:** Every skill enforces a 4-phase contract (`Detect → Codemod → Manual Checklist → Verify`) so agents never skip preflight scanning or declare victory with leftover deprecated APIs.
- **Zero-Friction Adoption:** Fully compliant with the open `agentskills.io` (`SKILL.md`) standard and installable via `npx skills add <owner>/agent-migrations`.
- **Zero-Dependency Tooling:** `scripts/validate_skills.py`, `detect.py`, and `verify.py` rely solely on Python 3.10+ stdlib so they work on Windows, macOS, Linux, and minimal CI containers.
- **Proven Quality:** Ship 2 fixture-verified starter skills (`python/pydantic-v1-to-v2`, `js/react-18-to-19`) with automated CI validation.

### Non-Goals (v0.1 MVP)
- Building a custom package manager CLI (we reuse `npx skills`).
- Hosting a live backend server or database.
- Replacing official framework codemods (we orchestrate them).

## 3. Target Users & Personas

| Persona | Needs | Primary Interaction |
| :--- | :--- | :--- |
| **Application Developer** | Upgrade a major dependency safely in minutes without memorizing 50 breaking changes. | Installs skill via `npx skills add`, prompts coding agent to migrate repo, reviews clean PR. |
| **AI Coding Agent** | Deterministic rules, machine-readable findings, clear step-by-step order, and a hard verification gate. | Reads `SKILL.md` frontmatter/body, runs `detect.py --json`, applies fixes, runs `verify.py`. |
| **Open-Source Contributor** | Fast, low-friction way to share a migration gotcha they just survived in production. | Submits Tier 1 gotcha-only PR, Tier 2 new skill PR, or Tier 3 fixture-backed PR. |
| **Framework / Library Maintainer** | Reduce broken-upgrade issues and AI hallucinations about their latest major release. | Co-maintains or endorses version-pinned `SKILL.md` + references + fixtures. |

## 4. Success Metrics

| Metric | v0.1 Target | v0.3 Target |
| :--- | :--- | :--- |
| CI Validation Pass Rate | 100% of skills pass `validate_skills.py` | 100% + fixture coverage badge |
| Starter Migration Skills | 2 (`pydantic-v1-to-v2`, `react-18-to-19`) | 10+ across JS, Python, Go, Rust |
| Zero-Leftover Verification | `verify.py` catches 100% of fixture `error` rules | AST-level detection with <2% false positives |
| Contributor Onboarding Time | <5 min for a gotcha PR using templates | <2 min via `contribute-migration` meta-skill |
| Benchmark Lift (Future) | N/A | Measurably higher pass rate vs raw LLM prompt |

## 5. Scope & Release Milestones

- **v0.1 MVP (Current):** Repo foundation, `AGENTS.md`, `CONTRIBUTING.md`, `skills/_template/`, `scripts/validate_skills.py`, `pydantic-v1-to-v2`, `react-18-to-19`, fixture tests, GitHub Actions CI, issue/PR templates.
- **v0.2 Expansion:** `tailwind-v3-to-v4`, `nextjs-14-to-16`, `langchain-to-langgraph`, `contribute-migration` meta-skill, automated `catalog.json` index.
- **v0.3 Precision & Scale:** Optional `ast-grep`/`GritQL`/`libcst` rule packs, multi-hop upgrade chaining, agent benchmark harness, `skills.sh` publishing, GitHub Pages explorer, Renovate/Dependabot PR integration.

## 6. Risks & Mitigations

| Risk | Mitigation |
| :--- | :--- |
| Regex scanners trigger false positives in comments/strings | Classify ambiguous rules as `warning` (non-blocking) vs `error` (blocking); add optional AST rules in v0.3. |
| Contributors or AI agents submit hallucinated breaking changes | Require upstream changelog links + version ranges on every entry; enforce PR checklist and CI fixture checks. |
| `SKILL.md` bloats context window | Hard CI limit of `<= 200 lines` per `SKILL.md`; offload deep details to `references/`. |
| Unsafe scripts contributed in PRs | Stdlib-only policy, code review gate, no network/destructive writes in `detect.py`/`verify.py`. |
