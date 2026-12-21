# Canonical Scanner JSON Output Schema

Every skill scanner (`scripts/detect.py` and `scripts/verify.py`) emits structured JSON when invoked with `--json` or `--format json`. This document is the single source of truth for that output contract, consumed by AI coding agents, CI checks, the future `catalog.json` index (**#6**), and the benchmark harness (**#31**).

The invariants below are enforced by `tests/test_skills_fixtures.py` and `tests/test_rule_metadata.py`.

---

## Top-Level Payload

```json
{
  "skill": "pydantic-v1-to-v2",
  "target": "./src",
  "summary": {
    "files_scanned": 12,
    "files_with_findings": 3,
    "errors": 2,
    "warnings": 1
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

### Top-Level Fields

| Field | Type | Required | Constraints |
| :--- | :--- | :---: | :--- |
| `skill` | `string` | Yes | Kebab-case identifier matching the skill directory name (e.g., `pydantic-v1-to-v2`). |
| `target` | `string` | Yes | String representation of the target path passed to the scanner (`str(target)`). |
| `summary` | `object` | Yes | Aggregate counts for the filtered report (see below). |
| `findings` | `array<object>` | Yes | Ordered list of detected rule matches (`[]` when clean). |

### `summary` Fields

| Field | Type | Constraints |
| :--- | :--- | :--- |
| `files_scanned` | `integer` | Total ecosystem-matching, non-ignored, non-excluded files scanned (`>= 0`). |
| `files_with_findings` | `integer` | Count of distinct `file` values present in `findings` (`len({f["file"] for f in findings})`). |
| `errors` | `integer` | Count of findings with `severity == "error"`. |
| `warnings` | `integer` | Count of findings with `severity == "warning"`. |

### `findings[]` Item Fields

| Field | Type | Constraints |
| :--- | :--- | :--- |
| `file` | `string` | POSIX-normalized relative path from `target` (must not contain `\` and must not be absolute). |
| `line` | `integer` | 1-based line number (`>= 1`). |
| `rule_id` | `string` | Matches `^[A-Z][A-Z0-9]*-\d{3}$` (unique within a single skill's `RULES`). |
| `severity` | `"error" \| "warning"` | `"error"` blocks `verify.py`; `"warning"` is advisory. |
| `message` | `string` | Non-empty human-readable description of the deprecated pattern. |
| `replacement` | `string` | Non-empty guidance for replacing or migrating the pattern. |
| `snippet` | `string` | Stripped matching source line, truncated to at most 160 characters (`line.strip()[:160]`). |

---

## Exit Code Contract

| Script | Exit `0` | Exit `1` | Exit `2` |
| :--- | :--- | :--- | :--- |
| `detect.py` | Clean: zero reported findings | One or more reported findings (`error` or `warning`) | Invalid or missing `target` directory (error printed to `stderr`) |
| `verify.py` | Pass: zero `error`-severity findings (advisory `warning` findings allowed) | Fail: one or more `error`-severity findings remain | Invalid or missing `target` directory (error printed to `stderr`) |

> **Note:** When `--severity error` is passed, findings are filtered to `severity == "error"` **before** computing `summary`, emitting output, and deciding `detect.py`'s exit code.

---

## CLI Flags & Precedence

```bash
python scripts/detect.py [TARGET_DIR] [--format {text,json}] [--json] [--exclude PATTERN]... [--severity {all,error}] [--quiet]
python scripts/verify.py [TARGET_DIR] [--format {text,json}] [--json] [--exclude PATTERN]... [--severity {all,error}] [--quiet]
```

| Flag | Default | Description |
| :--- | :--- | :--- |
| `TARGET_DIR` | `.` | Directory to scan or verify. |
| `--format {text,json}` | `None` (renders `text`) | Explicitly choose output format. |
| `--json` | `False` | Backwards-compatible alias for `--format json`. |
| `--exclude PATTERN` | `[]` | Repeatable directory name or glob pattern to skip. |
| `--severity {all,error}` | `all` | Filter reported findings to all severities or only `error`. |
| `--quiet` | `False` | Suppress report output on `stdout` while preserving exit codes. |

### Precedence Rules

1. **`--format` vs. `--json`:** `--format` always takes precedence over `--json` when both are provided (for example, `--json --format text` outputs plain text).
2. **Format resolution:** If `--format` is omitted (`None`), JSON is emitted if and only if `--json` is set; otherwise plain text is emitted.
3. **`--quiet`:** Suppresses all report output on `stdout` regardless of `--format` or `--json`. Invalid-target errors still print to `stderr` with exit code `2`.
4. **Ignore list:** Built-in `IGNORE_DIRS` are always skipped, and any `--exclude` patterns are applied in addition to them.

---

## Related Docs

- [Project-docs/API.md](../Project-docs/API.md) — CLI & Python module contracts
- [Project-docs/Database.md](../Project-docs/Database.md) — File-based storage layout and future `catalog.json` schema
- [tests/test_skills_fixtures.py](../tests/test_skills_fixtures.py) — Runtime assertions verifying this schema
- [tests/test_rule_metadata.py](../tests/test_rule_metadata.py) — Static AST assertions verifying `RULES` metadata
