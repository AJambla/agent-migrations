# Data Model & Storage Schema — agent-migrations

> **Note:** `agent-migrations` v0.1 MVP uses **no relational or NoSQL database**. The Git repository itself is the immutable, version-controlled source of truth, and all data models are structured **file-based schemas** (YAML frontmatter, Markdown, and JSON).

---

## 1. File-Based Storage Layout (Source of Truth)

| Entity | Path Pattern | Format | Role |
| :--- | :--- | :--- | :--- |
| **Skill Metadata & Instructions** | `skills/<ecosystem>/<name>/SKILL.md` | YAML frontmatter + Markdown | Primary record discovered by agents and validator. |
| **Breaking Changes Table** | `skills/<ecosystem>/<name>/references/breaking-changes.md` | Markdown table | Structured Old API → New API → Auto/Manual → Risk map. |
| **Gotchas Log** | `skills/<ecosystem>/<name>/references/gotchas.md` | Structured Markdown entries | Symptom, Cause, Verified Fix, Version range, Upstream link. |
| **Detection / Verification Rules** | `skills/<ecosystem>/<name>/scripts/{detect,verify}.py` | Python dataclass/dict list | Declarative rule definitions executed against target repos. |
| **Test Fixtures** | `fixtures/<name>/{before,expected}/**` | Sample source code | Ground-truth regression corpus for CI. |

## 2. `SKILL.md` Frontmatter Schema

```yaml
name: string                 # REQUIRED. Kebab-case, <= 64 chars, matches folder name
description: string          # REQUIRED. Non-empty, <= 1024 chars, includes trigger guidance
license: string              # OPTIONAL. SPDX identifier (default: MIT)
compatibility: string        # OPTIONAL. Runtime / CLI requirements (<= 500 chars)
metadata:                    # REQUIRED mapping
  ecosystem: string          # REQUIRED. e.g., "python", "js", "go", "rust"
  from_version: string       # REQUIRED. e.g., "1.x", "18.x"
  to_version: string         # REQUIRED. e.g., "2.x", "19.x"
  risk_level: enum           # REQUIRED. "low" | "medium" | "high"
  last_verified: ISO-8601    # REQUIRED. "YYYY-MM-DD"
```

## 3. Scan Finding Schema (`detect.py --json` / `verify.py --json`)

> For the full canonical specification (constraints, exit codes, CLI flags, and precedence rules), see [docs/scanner-schema.md](../docs/scanner-schema.md).

```json
{
  "skill": "pydantic-v1-to-v2",
  "target": "./src",
  "summary": {
    "files_scanned": 12,
    "files_with_findings": 3,
    "errors": 4,
    "warnings": 2
  },
  "findings": [
    {
      "file": "app_models.py",
      "line": 12,
      "rule_id": "PYD-001",
      "severity": "error",
      "message": "Pydantic v1 @validator is deprecated in v2.",
      "replacement": "Use @field_validator(...) with @classmethod.",
      "snippet": "@validator('email')"
    }
  ]
}
```

### Field Definitions
- `file`: POSIX-normalized path relative to `target`.
- `line`: 1-based line number.
- `rule_id`: Unique uppercase prefix + 3-digit ID (e.g., `PYD-001`, `R19-005`).
- `severity`: `"error"` (blocks `verify.py`) or `"warning"` (advisory).
- `snippet`: Trimmed matching source line (truncated if overly long).

## 4. Generated Index Schema (`catalog.json`)

Run `python scripts/build_catalog.py` for JSON on stdout or add `--output catalog.json`
to save it. The generator validates the published skills, omits the template and
sorts entries by ID. CI compares the two output modes in a temporary directory.

For reproducible builds, `generated_at` uses midnight UTC on the latest
`last_verified` date (the Unix epoch for an empty catalog). Rule counts come
from the detector's literal `RULES` declaration without executing the detector.

Example entry:

```json
{
  "schema_version": "1.0",
  "generated_at": "2026-12-21T00:00:00Z",
  "skills": [
    {
      "id": "python/pydantic-v1-to-v2",
      "name": "pydantic-v1-to-v2",
      "ecosystem": "python",
      "from_version": "1.x",
      "to_version": "2.x",
      "risk_level": "medium",
      "last_verified": "2026-12-21",
      "has_fixtures": true,
      "rule_count": 16,
      "path": "skills/python/pydantic-v1-to-v2"
    }
  ]
}
```

## 5. Data Integrity Guarantees
- Every PR modifying `skills/` runs `scripts/validate_skills.py` to enforce schema conformance.
- Every Tier 3 skill maps 1:1 to `fixtures/<name>/before/` and `fixtures/<name>/expected/`.
- Generate `catalog.json` on demand and keep the derived file out of version control.
