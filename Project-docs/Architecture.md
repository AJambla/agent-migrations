# Architecture — agent-migrations

## 1. High-Level Design

`agent-migrations` is built around two decoupled loops:
1. **Execution Loop (Runtime):** How an AI coding agent safely migrates a user's repository using a skill.
2. **Contribution & CI Loop (Repository):** How developers and AI agents add/update skills without breaking schema quality or accuracy.

```mermaid
flowchart LR
    User["Developer / Repo"] --> CLI["npx skills add"]
    CLI --> Skill["skills/&lt;eco&gt;/&lt;name&gt;/SKILL.md"]
    Skill --> Agent["AI Coding Agent"]

    subgraph Loop["4-Phase Migration Contract"]
        P1["1. Preflight: scripts/detect.py"]
        P2["2. Codemod: Official Ecosystem Tool"]
        P3["3. Semantic Pass: references/*.md"]
        P4["4. Gate: scripts/verify.py + Tests"]
        P1 --> P2 --> P3 --> P4
    end

    Agent --> P1
    P4 -->|"Exit 1 (errors left)"| P3
    P4 -->|"Exit 0 (clean)"| Done["Clean Migration PR"]
```

## 2. Progressive Disclosure Lifecycle

To keep LLM context windows lean and avoid hallucinated drift:

1. **Discovery:** Agent reads *only* YAML frontmatter (`name`, `description`) from installed skills.
2. **Activation:** When a task matches the `description`, the agent loads `SKILL.md` (`<= 200` lines).
3. **Selective Reference Loading:** Only when hitting a specific breaking change or edge case does the agent read `references/breaking-changes.md` or `references/gotchas.md`.
4. **Deterministic Execution:** Instead of guessing deprecated patterns via LLM recall, the agent executes `scripts/detect.py` and `scripts/verify.py` and branches on exit codes (`0`/`1`/`2`) or `--json` output.

## 3. Repository Component Boundaries

```mermaid
flowchart TD
    Root["agent-migrations/"]
    Root --> Skills["skills/ (Skill Packages)"]
    Root --> Fixtures["fixtures/ (Before & Expected Repos)"]
    Root --> Scripts["scripts/validate_skills.py"]
    Root --> Tests["tests/ (unittest Suite)"]
    Root --> CI[".github/workflows/validate.yml"]

    Skills --> Tpl["_template/"]
    Skills --> Py["python/pydantic-v1-to-v2/"]
    Skills --> JS["js/react-18-to-19/"]

    CI --> Scripts
    CI --> Tests
    Tests --> Scripts
    Tests --> Fixtures
    Tests --> Py
    Tests --> JS
```

### Portability Decision
Each skill folder (`skills/<eco>/<name>/`) is **completely self-contained** with zero cross-directory imports into `scripts/` or other skills. That way, when `npx skills add --skill <name>` copies a single folder into a user's project (`.claude/skills/`, `.agents/skills/`, etc.), `detect.py` and `verify.py` work immediately out of the box.

## 4. CI Validation Pipeline

```mermaid
sequenceDiagram
    participant PR as Pull Request
    participant GH as GitHub Actions
    participant Val as validate_skills.py
    participant Test as unittest Suite

    PR->>GH: Push / Open PR
    GH->>Val: Run schema, link, line-budget & py_compile checks
    Val-->>GH: Exit 0 (pass) or Exit 1 (errors)
    GH->>Test: Run validator tests + fixture tests (Py 3.10 & 3.12)
    Test-->>GH: Exit 0 (pass) or Exit 1 (fail)
```

## 5. Extension Points (Future)
- **AST Engines (v0.3):** Swap/augment regex rule lists inside `detect.py`/`verify.py` with optional `ast-grep` or `libcst` adapters while keeping the exact same CLI exit code and `--json` contract.
- **Catalog Generator (v0.2):** Read-only script reading `validate_repo()` output to emit `catalog.json` for `skills.sh` and GitHub Pages.
- **Multi-Hop Orchestrator (v0.3):** Graph resolver chaining `from_version` → `to_version` edges across skills in the same ecosystem.
