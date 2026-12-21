# Tech Stack — agent-migrations

The v0.1 stack is deliberately minimal: **zero third-party runtime dependencies**, maximum portability across Windows, macOS, Linux, and CI containers.

---

## 1. v0.1 MVP Stack

| Layer | Technology | Version / Spec | Rationale |
| :--- | :--- | :--- | :--- |
| **Skill Format** | Open Agent Skills (`SKILL.md`) | `agentskills.io` spec | Works natively across Claude Code, Cursor, Codex, Copilot, Windsurf, Gemini CLI, and `npx skills`. |
| **Distribution** | `skills.sh` / `npx skills` CLI | External ecosystem | Avoids reinventing a custom package manager CLI; installs directly from GitHub. |
| **Validator & Scripts** | Python | `3.10+` (stdlib only) | Zero `pip install` step; built-in `argparse`, `pathlib`, `re`, `json`, `py_compile`, `sys`. |
| **Testing** | Python `unittest` | stdlib | Runs identically everywhere with `python -m unittest discover -s tests -v`. |
| **Docs & Governance** | GitHub Flavored Markdown + YAML | — | Readable by both humans and LLMs; low token overhead. |
| **CI / Automation** | GitHub Actions | `ubuntu-latest` (Python `3.10`, `3.12`) | Free for open source; fast (<15s) PR checks. |
| **Version Control** | Git | `2.x` | Standard open-source PR workflow. |
| **License** | MIT | — | Maximum adoption for individuals and enterprises. |

### Python Stdlib Modules Used
- `argparse` — CLI flag parsing (`--json`, `--skills-dir`, `--include-template`).
- `pathlib` — Cross-platform POSIX/Windows path handling.
- `re` — Frontmatter parsing, kebab-case checks, link extraction, deprecated API rules.
- `json` — Structured `--json` output for agents and CI.
- `py_compile` — Syntax verification of every skill script during CI validation.
- `unittest` & `tempfile` & `subprocess` — Isolated unit & end-to-end fixture testing.

## 2. Ecosystem Codemods Referenced (Not Bundled)

Skills instruct agents to invoke official upstream codemods in the **target user's project**, keeping `agent-migrations` lightweight:
- **Pydantic v1 → v2:** `bump-pydantic` (`pipx run bump-pydantic .` or `uvx bump-pydantic .`).
- **React 18 → 19:** `npx codemod@latest react/19/migration-recipe`, `npx types-react-codemod@latest preset-19 ./src`.

## 3. Future Stack Additions (v0.2 – v0.3)

| Addition | Milestone | Purpose |
| :--- | :--- | :--- |
| **`ast-grep` / `GritQL` / `libcst`** | v0.3 | Optional AST-level rule packs for zero-false-positive detection & transforms. |
| **Static Site Generator / GitHub Pages** | v0.3 | Lightweight HTML/JS explorer consuming generated `catalog.json`. |
| **Renovate / GitHub App / Action** | v0.3 | Auto-comment matching migration skill on major dependency bump PRs. |

## 4. Compatibility Matrix

- **OS:** Windows 10/11 (PowerShell), macOS, Linux (Ubuntu/Debian/Alpine).
- **Python:** 3.10, 3.11, 3.12, 3.13, 3.14.
- **Coding Agents:** Any agent supporting `SKILL.md` or filesystem script execution.
