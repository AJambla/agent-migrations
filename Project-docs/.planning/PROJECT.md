# agent-migrations

## Vision

**agent-migrations** is an open-source, cross-ecosystem library of **executable migration & upgrade playbook skills** for AI coding agents and developers. Instead of prose checklists that agents skim or ignore, every migration skill follows a strict 4-phase contract: **Detect → Codemod → Semantic Checklist → Verify**.

## Core Value

Coding agents routinely hallucinate deprecated APIs and leave codebases half-migrated during major framework upgrades. `agent-migrations` eliminates both failure modes by pairing:
- The open **Agent Skills (`SKILL.md`)** specification (`agentskills.io`) for instant compatibility with Claude Code, Cursor, Codex, Copilot, Windsurf, Gemini CLI, and `npx skills add`.
- **Deterministic Python 3 stdlib scripts** for preflight detection, safe mechanical rewrites (or wrapping official codemods), and zero-leftover verification gates.
- **Fixture-backed CI tests** proving every skill actually migrates real broken "before" code cleanly.

## Locked Decisions

- **Repository Name:** `agent-migrations`
- **License:** MIT
- **Validator & Tooling Runtime:** Python 3 stdlib (zero external dependencies; runs anywhere including minimal CI)
- **MVP Starter Skills (v0.1):**
  - `python/pydantic-v1-to-v2`
  - `js/react-18-to-19`
- **Skill Standard:** `agentskills.io` `SKILL.md` frontmatter (`name`, `description`, `license`, `compatibility`, `metadata`) with progressive disclosure (`scripts/` and `references/` loaded on demand)
- **Dual-Contributor Model:** First-class workflows for both **human developers** (`CONTRIBUTING.md`, issue/PR templates, gotcha-only PRs) and **AI agents** (`AGENTS.md`, future `contribute-migration` meta-skill)

## Constraints

- Zero third-party dependencies for `scripts/validate_skills.py`, `detect.py`, and `verify.py` (Python 3.10+ stdlib).
- Each skill folder (`skills/<eco>/<name>/`) must be **self-contained** with zero cross-directory imports so `npx skills add --skill <name>` works out of the box (`Project-docs/Architecture.md`).
- Every migration skill's `SKILL.md` must stay concise (<= 200 lines) with deep details offloaded to `references/`.
- Every breaking change or gotcha must cite a version range and official upstream migration reference.
- `detect.py` and `verify.py` must be strictly read-only, zero-network, and free of `subprocess`/`urllib`/`http`/`socket`/`eval`/`exec`/`shutil.rmtree` (`Project-docs/Security.md`).
- Every `SKILL.md` must advise running migrations on a clean Git branch before executing codemods.
- Must work cleanly on both POSIX (Linux/macOS CI) and Windows (PowerShell / Python).

## Canonical Documentation (`Project-docs/`)

- `Project-docs/PRD.md`, `Feature.md`, `UIUX.md`, `Techstack.md`, `Database.md`, `API.md`, `Architecture.md`, `Security.md`

## Out of Scope for v0.1 MVP

- Custom CLI package manager (rely on `npx skills add <owner>/agent-migrations`).
- Web portal / hosted search site (covered in Future Roadmap).
- Full enterprise OpenRewrite / GritQL runner integration (covered in Future Roadmap).
- Additional migration skills beyond `pydantic-v1-to-v2` and `react-18-to-19` (tracked in Future Roadmap).
