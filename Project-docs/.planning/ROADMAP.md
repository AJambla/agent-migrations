# Roadmap — agent-migrations

> **Dual Goal:** Grow **stars and community adoption** (coverage, proof, zero-friction discovery) alongside **production-grade reliability** (AST precision, real-repo sweeps, multi-hop safety).

---

## Version & Phase Overview

**Phases** track internal build order. **Versions** (`vX.Y.Z`) track public releases. Each completed phase maps to one minor release.

| Version | Phase | Status | What Ships |
| :--- | :--- | :--- | :--- |
| **`v0.1.0`** | **Phases 1–4** | Released | Repo foundation, validator, 2 starter skills (`pydantic-v1-to-v2`, `react-18-to-19`), baseline CI |
| **`v0.2.0`** | **Hardening (Part 1)** | Released (PR **#77**) | Security checks, `--format json\|text`, `--severity`/`--quiet`, FAQ, rule metadata tests *(merged to `main`, untagged)* |
| **`v0.3.0`** | **Phase 6 (Part 1)** | Released (PR **#90**) | JSON schema (**#83**), `build_catalog.py` (**#6**), error-rule fixtures (**#57**), external link check (**#49**) *(current latest tag on `main`)* |
| **`v0.3.1`** | **Phase 6 (Wrap-up)** | On `develop` | Cross-OS CI (**#25**), `new_skill.py` (**#48**), `release.yml` (**#56**), `contribute-migration` (**#10**) |
| **`v0.4.0`** | **Phase 7** | **Next** | `tailwind-v3-to-v4` (**#7**), `langchain-to-langgraph` (**#9**), `detect_stack.py` |
| **`v0.5.0`** | **Phase 8** | Planned | Benchmark harness (**#31**), GitHub Pages catalog (**#32**), `skills.sh` (**#33**), prompt recipes |
| **`v0.6.0`** | **Phase 9** | Planned | `codemod.py --dry-run` (**#26**), `ast-grep` (**#28**), `libcst` (**#29**), real-repo FP sweep |
| **`v0.7.0`** | **Phase 10** | Planned | Next.js `13 -> 16` chain (**#38–#40**), multi-hop graph (**#30**), Renovate/Dependabot Action (**#33**), freshness check |
| **`v1.0.0`** | **Phase 11 (Wave 1)** | Planned | Stable schema/contract, Wave 1 skills (**#41–#47**), public benchmarks |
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
- [ ] `python/langchain-to-langgraph` (**#9**) — legacy chains/agents to `StateGraph`
- [ ] *(Planned)* `scripts/detect_stack.py` — inspect `package.json`, `pyproject.toml`, `go.mod`, etc. and recommend matching migration skills

### Phase 8: Proof & Discovery (`v0.5.0`) — *Stars + Trust*

- [ ] Agent evaluation benchmark harness (**#31**) — compare raw agent vs. agent + skill (pass rate, leftover deprecated APIs, token cost)
- [ ] Lightweight searchable GitHub Pages catalog browser from `catalog.json` (**#32**)
- [ ] Publish to `skills.sh` directory (**#33**, part 1)
- [ ] *(Planned)* Agent-agnostic prompt recipes for Claude Code, Cursor, Codex, and GitHub Copilot
- [ ] *(Planned)* Public benchmark report table updated on each release

### Phase 9: Production Precision (`v0.6.0`) — *Deep Reliability*

- [ ] Optional `scripts/codemod.py --dry-run` wrapper contract (**#26**)
- [ ] Optional `--engine ast-grep` / `GritQL` rule pack for `js/react-18-to-19` (**#28**)
- [ ] Optional `--engine libcst` AST engine for `python/pydantic-v1-to-v2` (**#29**)
- [ ] *(Planned)* Real-repo false-positive sweep — populate `fixtures/xrepo-manifest.json` with pinned OSS repos and run weekly checks

### Phase 10: Multi-Hop & Automation (`v0.7.0`) — *Scale + CI Integration*

- [ ] Next.js multi-hop skill chain:
  - `js/nextjs-13-to-14` (**#38**)
  - `js/nextjs-14-to-15` (**#39**)
  - `js/nextjs-15-to-16` (**#40**)
- [ ] Multi-hop upgrade graph chaining design & runner (**#30**)
- [ ] Renovate / Dependabot suggestion GitHub Action (**#33**, part 2)
- [ ] *(Planned)* Skill freshness policy — auto-flag skills whose `last_verified` date is older than 6 months

### Phase 11: Multi-Ecosystem Scale (`v1.0.0` / `v1.x+`) — *Broad Market Coverage*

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
