# UI / UX & Developer Experience (DX) — agent-migrations

`agent-migrations` is a CLI- and Agent-first open-source repository. In v0.1, there is **no graphical web UI**—the "UI" is the **developer experience (DX)**, **CLI output formatting**, **Markdown readability**, and **agent prompt ergonomics**.

---

## 1. Core UX Principles

1. **Zero Surprise Edits:** Agents always run `detect.py` first and summarize the blast radius (file count, error count, warning count) before modifying code.
2. **Actionable, Not Noisy:** Every finding includes the exact `file:line`, rule ID, severity, problem summary, and concrete replacement—never vague advice like "update your models".
3. **Hard Pass/Fail Signals:** Blocking issues are `error` (exit `1` in `verify.py`); advisory items are `warning` (exit `0` when no errors remain). Agents and humans never guess whether a migration is finished.
4. **Progressive Disclosure:** `SKILL.md` stays short (`<= 200` lines) and scannable so both humans and LLM context windows stay focused. Deep tables and code diffs live in `references/`.
5. **Dual Readability:** Every CLI command outputs clean plain text for human terminals and deterministic JSON (`--json`) for agents and CI scripts.

## 2. Primary User Journeys

### Journey A: Developer Installing & Running a Migration
```text
1. Developer runs: npx skills add <owner>/agent-migrations --skill pydantic-v1-to-v2
2. Developer prompts agent: "Migrate this repo from Pydantic v1 to v2."
3. Agent activates SKILL.md -> runs detect.py -> reports 14 errors, 3 warnings.
4. Agent runs official codemod (bump-pydantic) -> fixes remaining manual checklist items.
5. Agent runs verify.py -> prints "PASS: 0 error(s), 2 warning(s)" -> runs pytest.
6. Developer reviews a clean, single-purpose git diff.
```

### Journey B: Human Contributing a Gotcha (Tier 1)
```text
1. Opens .github/ISSUE_TEMPLATE/report-gotcha.yml OR edits references/gotchas.md directly.
2. Fills 4 fields: Symptom, Cause, Verified Fix (Before/After), Version + Upstream URL.
3. CI validates Markdown links and structure in <10 seconds.
```

### Journey C: AI Agent Contributing a Skill (v0.2+)
```text
1. Developer says: "Use contribute-migration to capture the gotchas we just hit."
2. Agent scaffolds from skills/_template/ -> adds rules + gotchas + fixtures.
3. Agent runs scripts/validate_skills.py && unittest -> opens draft PR.
```

## 3. CLI Output Ergonomics

### Human-Readable Output (Default)
```text
[PYD-001] ERROR app_models.py:12 — Replace @validator(...) with @field_validator(...) + @classmethod
[PYD-010] WARN  app_models.py:29 — Replace orm_mode = True with model_config = ConfigDict(from_attributes=True)

Summary: 1 error(s), 1 warning(s) across 1 file(s).
```

### Machine-Readable Output (`--json`)
Clean JSON emitted strictly to `stdout`; diagnostic/path errors emitted to `stderr` so pipes like `python detect.py . --json | jq` never break.

## 4. Visual / Information Hierarchy in `SKILL.md`
Every `SKILL.md` follows a predictable scan order:
1. YAML Frontmatter (discovery trigger)
2. 1-paragraph overview + supported version range
3. **Phase 1: Preflight / Detect** (copyable command)
4. **Phase 2: Codemod** (copyable official tool command)
5. **Phase 3: Manual Checklist** (short links into `references/`)
6. **Phase 4: Verification Gate** (copyable `verify.py` + test command + hard stop rule)

## 5. Future Web Directory UX (v0.3)
When the static GitHub Pages browser is built from `catalog.json`:
- Instant client-side search & filter by ecosystem (`python`, `js`, `go`, `rust`), package, and `risk_level`.
- One-click copy buttons for `npx skills add ...` install commands.
- Badge display for **Fixture-Verified (Gold)** vs **Schema-Verified**.
- Dark/light system theme with zero tracking and static hosting.
