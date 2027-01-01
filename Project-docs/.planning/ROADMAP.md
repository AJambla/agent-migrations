# Roadmap — agent-migrations

> **Dual Goal:** Grow **stars and community adoption** (coverage, proof, zero-friction discovery) alongside **production-grade reliability** (AST precision, real-repo sweeps, multi-hop safety).

---

## Version & Phase Overview

**Phases** track internal build order. **Versions** (`vX.Y.Z`) track public releases. Each completed phase maps to one minor release.

| Version | Phase | Status | What Ships |
| :--- | :--- | :--- | :--- |
| **`v0.1.0`** | **Phases 1–4** | Released | Repo foundation, validator, 2 starter skills (`pydantic-v1-to-v2`, `react-18-to-19`), baseline CI |
| **`v0.2.0`** | **Hardening (Part 1)** | Released (PR **#77**) | Security checks, `--format json\|text`, `--severity`/`--quiet`, FAQ, rule metadata tests *(merged to `main`, untagged)* |
| **`v0.3.0`** | **Phase 6 (Part 1)** | Released (PR **#90**) | JSON schema (**#83**), `build_catalog.py` (**#6**), error-rule fixtures (**#57**), external link check (**#49**) |
| **`v0.3.1`** | **Phase 6 (Wrap-up)** | Released | Cross-OS CI (**#25**), `new_skill.py` (**#48**), `release.yml` (**#56**), `contribute-migration` (**#10**) |
| **`v0.3.2`** | **Phases 7–10 (Contributor Tooling)** | Released | `detect_stack.py` (**#104**), skill freshness warnings (**#105**), pinned xrepo manifest and manual sweep guidance (**#106**), agent prompts (**#107**) |
| **`v0.4.0`** | **Phase 7** | **Next** | `tailwind-v3-to-v4` (**#7**), `langchain-to-langgraph` (**#9**) |
| **`v0.5.0`** | **Phase 8** | Planned | Benchmark harness (**#31**), GitHub Pages catalog (**#32**), `skills.sh` (**#33**) |
| **`v0.6.0`** | **Phase 9** | Planned | `codemod.py --dry-run` (**#26**), `ast-grep` (**#28**), `libcst` (**#29**), automated real-repo FP sweep |
| **`v0.7.0`** | **Phase 10** | Planned | Next.js `13 -> 16` chain (**#38–#40**), multi-hop graph (**#30**), Renovate/Dependabot Action (**#33**) |
| **`v1.0.0`** | **Phase 11 (Wave 1)** | Planned | Stable schema/contract, Wave 1 skills (**#41–#47**), public benchmarks, PyPI package (`pip install agent-migrations`) |
| **`v1.x+`** | **Phase 11 (Waves 2–3)** | Planned | Enterprise/Mobile (Java, Rust, .NET, Rails, Laravel, Swift/Flutter) + Infra/AI SDKs (Terraform, K8s, Actions, Docker, AI SDKs) |

**Versioning rule:**
- **Patch (`v0.3.1`):** Bug fixes, gotcha additions, CI/doc wrap-ups.
- **Minor (`v0.4.0`):** New migration skills or backward-compatible features.
- **Major (`v1.0.0` / `v2.0.0`):** Stable contract release (`v1.0.0`) or breaking contract changes (`v2.0.0`).

---

## Completed Foundation (v0.1.0 – Phase 6)

| Phase | Name | Deliverables | Status |
| :--- | :--- | :--- | :--- |
| **1–4** | **MVP Foundation & Starter Skills** | Repo governance, `skills/_template/`, `scripts/validate_skills.py`, `skills/python/pydantic-v1-to-v2/`, `skills/js/react-18-to-19/`, fixtures, baseline CI | **Done** |
| **6** | **Hardening & Contributor Tooling** | Static AST security check (**#5**), self-containment check (**#50**), branch safety check (**#22**), `--format json\|text` (**#27**), `--severity` & `--quiet` (**#52**), error-rule fixture coverage (**#57**), rule metadata tests (**#51**), comment/docstring/HTTP `.json()` FP fixes (**#3**), `scripts/build_catalog.py` (**#6**), `scripts/new_skill.py` (**#48**), external link check (**#49**), SHA-pinned actions + cross-OS CI (**#25**), `CHANGELOG.md` + `.github/workflows/release.yml` (**#56**), `skills/contribute-migration/SKILL.md` (**#10**), `docs/scanner-schema.md` (**#83**), Troubleshooting & FAQ (**#54**) | **Done** |

---

## Future Roadmap (Phases 7–11)

### Phase 7: Core Skills Pack (`v0.4.0`) — *Adoption + Real Use*

- [ ] `js/tailwind-v3-to-v4` (**#7**) — CSS-first `@theme`, removed `@tailwind` directives, renamed utilities, `npx @tailwindcss/upgrade`
- [x] `python/langchain-to-langgraph` (**#9**) — legacy chains/agents to `StateGraph`
- [x] `scripts/detect_stack.py` (**#104**, shipped in `v0.3.2`) — inspect `package.json`, `pyproject.toml`, `go.mod`, etc. and recommend matching migration skills

#### Patch follow-ups (`v0.4.1`)

- [ ] Include `("react", "react-dom")` in `test_skill_packages_includes_npm_aliases_only_for_js` (`tests/test_detect_stack.py`, follow-up to PR **#135**)
- [ ] Handle `import pydantic_settings as <alias>` in `pydantic-v1-to-v2` `PYD-017` nullable-field detection (`skills/python/pydantic-v1-to-v2/scripts/detect.py`, follow-up to PR **#136**)
- [ ] Strengthen `_check_catalog()` type checks in `scripts/ci_check.py` (`rule_count` is `int` and not `bool`; non-empty strings for `id`/`path`, follow-up to PR **#137**)
- [ ] Fix stale rule ID ranges in `skills/js/react-18-to-19/SKILL.md` (`R19-001`–`R19-010` missing `R19-011`) and `skills/python/pydantic-v1-to-v2/SKILL.md` (`PYD-001`–`PYD-010` missing `PYD-011`–`PYD-017`) — drop hardcoded end numbers and point to `scripts/detect.py` for full rule IDs (and verify `references/breaking-changes.md` matches) (**P2**)
- [ ] Replace hardcoded rule counts (`11` / `16`–`17`) in `tests/test_build_catalog.py` with dynamic checks using `count_rules(skill / "scripts/detect.py")` so new rules/skills don't cause test merge conflicts (**P3**)
- [ ] Small additive `langchain-to-langgraph` follow-ups (extra `LCG-*` rules, gotchas, and fixture edge cases)

### Phase 8: Proof & Discovery (`v0.5.0`) — *Stars + Trust*

- [ ] Agent evaluation benchmark harness (**#31**) — compare raw agent vs. agent + skill (pass rate, leftover deprecated APIs, token cost)
- [ ] Lightweight searchable GitHub Pages catalog browser from `catalog.json` (**#32**)
- [ ] Publish to `skills.sh` directory (**#33**, part 1)
- [x] Agent-agnostic prompt recipes (**#107**, shipped in `v0.3.2`) — `docs/agent-prompts.md` covers Claude Code, Cursor, Codex CLI, Gemini CLI, and GitHub Copilot
- [ ] *(Planned)* Public benchmark report table updated on each release
- [ ] *(Planned)* `python/langchain-v0-to-v1` (new self-contained skill / separate issue) — RAG/vectorstore migrations, provider wrapper splits (`langchain-openai`, `langchain-anthropic`), and LangServe migrations

### Phase 9: Production Precision (`v0.6.0`) — *Deep Reliability*

- [ ] Optional `scripts/codemod.py --dry-run` wrapper contract (**#26**)
- [ ] Optional `--engine ast-grep` / `GritQL` rule pack for `js/react-18-to-19` (**#28**)
- [ ] Optional `--engine libcst` AST engine for `python/pydantic-v1-to-v2` (**#29**)
- [x] Real-repo false-positive sweep groundwork (**#106**, shipped in `v0.3.2`) — populated `fixtures/xrepo-manifest.json` with pinned OSS repos and documented the manual sweep procedure in `fixtures/README.md`
- [ ] *(Planned)* Automate weekly real-repo false-positive sweeps

### Phase 10: Multi-Hop & Automation (`v0.7.0`) — *Scale + CI Integration*

- [ ] Next.js multi-hop skill chain:
  - `js/nextjs-13-to-14` (**#38**)
  - `js/nextjs-14-to-15` (**#39**)
  - `js/nextjs-15-to-16` (**#40**)
- [ ] Multi-hop upgrade graph chaining design & runner (**#30**)
- [ ] Renovate / Dependabot suggestion GitHub Action (**#33**, part 2)
- [x] Skill freshness policy (**#105**, shipped in `v0.3.2`) — warn (non-blocking) when `metadata.last_verified` is older than 180 days

### Phase 11: Multi-Ecosystem Scale (`v1.0.0` / `v1.x+`) — *Broad Market Coverage*

- [ ] *(Planned)* Publish `agent-migrations` to PyPI (`v1.0.0`) — zero-dependency `pyproject.toml`, CLI entry point (`pip install` / `uvx` / `pipx`), bundled `skills/` package data, and GitHub Actions Trusted Publishing workflow
- [ ] *(Planned)* GHCR / Docker image — tiny container image for locked-down CI pipelines to run `detect` / `verify` without managing Python environments
- [ ] *(Planned, optional)* Homebrew tap — macOS/Linux CLI installation for `agent-migrations`

#### Software & Tooling Integrations *(Planned)*
- [ ] **MCP Server wrapper** — expose `detect.py` and `verify.py` as Model Context Protocol tools; list on the official MCP Registry, Smithery, Glama, and `awesome-mcp-servers` so MCP clients (Claude Desktop, Cursor, Windsurf, Cline, Zed) can run scans directly without shell prompts
- [ ] **GitHub Action (GitHub Marketplace)** — reusable Action for PRs/dependency bump branches that posts the `detect.py` blast radius as a PR comment and fails the check if `verify.py` exits `1`
- [ ] **`pre-commit` hook** — root `.pre-commit-hooks.yaml` so teams can block deprecated APIs (e.g., `@validator`, `ReactDOM.render`) directly on commit with zero extra setup
- [ ] **SARIF output (`--format sarif`)** — emit SARIF from `detect.py` so findings appear natively in GitHub Code Scanning / Security tabs with inline PR annotations
- [ ] **Claude Code plugin marketplace** — wrap the repo with plugin metadata so Claude Code users can install it via the native plugin flow
- [ ] **VS Code / Cursor extension *(later)*** — lightweight wrapper running `detect.py` in the background to underline deprecated APIs inline

Because every scanner is zero-dependency Python 3.10+ stdlib, `agent-migrations` can scale across code, config, and infrastructure stacks in **3 waves**:

#### Wave 1 — Core Languages (Current & Backlogged)
- **JS/TS:** `js/vite-v5-to-v6` (**#41**), `js/eslint-v8-to-v9` (**#42**), `js/zod-v3-to-v4` (**#43**)
- **Python:** `python/sqlalchemy-v1-to-v2` (**#44**), `python/fastapi-pydantic-v1-to-v2` (**#45**), `python/pytest-v7-to-v8` (**#46**)
- **Go:** `go/go-1-21-to-1-24` (**#47**)

#### Wave 2 — Enterprise & Mobile Ecosystems
- **Java / Kotlin:** Spring Boot `2 -> 3` (`javax` -> `jakarta`), Java `17 -> 21`
- **Rust:** Edition migrations and major crate upgrades
- **.NET / C#:** Major .NET / ASP.NET Core upgrades
- **Ruby:** Rails `7 -> 8`
- **PHP:** Laravel `10 -> 12`
- **Mobile (Swift / Flutter):** Swift `5 -> 6`, Flutter `3.x`

#### Wave 3 — Infrastructure, Cloud & AI SDKs
- **Terraform / OpenTofu:** Provider and module breaking changes
- **Kubernetes:** Deprecated API version migrations (`v1beta1` -> `v1`)
- **GitHub Actions / CI YAML:** Deprecated runner/action/syntax upgrades
- **Docker:** `Dockerfile` / Compose deprecations
- **AI SDKs:** Fast-moving breaking changes (`langchain`, `openai`, `anthropic`, Vercel `ai` SDK)

> **Rollout rule:** Prove quality and benchmarks in **Wave 1** first. Add each **Wave 2** or **Wave 3** ecosystem starting with 1 flagship skill backed by hand-verified fixtures and official upstream docs. Encourage community PRs via `skills/contribute-migration/SKILL.md`.

---

## Tracking Note

- Master issue triage and dependency map live in GitHub issue **#58**.
- Open items marked *(Planned)* above are roadmap ideas not yet tracked as standalone GitHub issues.
