# CLI & Module API Contracts — agent-migrations

> `agent-migrations` exposes **CLI and Python module interfaces** rather than HTTP/REST APIs. All commands follow strict, stable contracts so coding agents and CI pipelines can invoke them reliably.

---

## 1. Repository Validator: `scripts/validate_skills.py`

### CLI Signature
```bash
python scripts/validate_skills.py [--skills-dir PATH] [--include-template]
```

| Flag | Default | Description |
| :--- | :--- | :--- |
| `--skills-dir` | `skills` | Root directory containing `<ecosystem>/<skill-name>/` folders. |
| `--include-template` | `False` | Also validate `skills/_template/` structure. |

### Exit Codes
| Code | Meaning |
| :--- | :--- |
| `0` | All discovered skills passed validation. |
| `1` | One or more validation errors found (details printed to `stderr`/`stdout`). |

### Public Python API
```python
def parse_frontmatter(text: str) -> tuple[dict[str, object], str]:
    """Parse YAML-subset frontmatter and return (metadata_dict, body_markdown)."""

def validate_skill(skill_dir: Path) -> list[str]:
    """Validate a single skill directory. Returns list of error strings (empty = valid)."""

def validate_repo(skills_root: Path, include_template: bool = False) -> list[str]:
    """Validate all skills under skills_root/<ecosystem>/<skill_name>/. Returns errors."""
```

---

## 2. Skill Detection Script: `skills/<eco>/<name>/scripts/detect.py`

### CLI Signature
```bash
python skills/<eco>/<name>/scripts/detect.py [TARGET_DIR] [--format {text,json}] [--json] [--exclude PATTERN]... [--severity {all,error}] [--quiet]
```

| Argument / Flag | Default | Description |
| :--- | :--- | :--- |
| `TARGET_DIR` | `.` | Path to the repository or subdirectory to scan. |
| `--format` | `text` | Output format: human-readable `text` or machine-readable `json` (see [docs/scanner-schema.md](../docs/scanner-schema.md)). Overrides `--json` when both are provided. |
| `--json` | `False` | Alias for `--format json` (kept for backwards compatibility). |
| `--exclude` | `[]` | Repeatable directory name or glob pattern to exclude from scanning. |
| `--severity` | `all` | Filter reported findings by severity (`all` or `error`). |
| `--quiet` | `False` | Suppress report output on `stdout` while preserving exit codes. |

### Exit Codes
| Code | Meaning |
| :--- | :--- |
| `0` | Scan completed cleanly; **0 findings** detected. |
| `1` | Scan completed; **1 or more findings** (`error` or `warning`) detected. |
| `2` | Invalid or missing `TARGET_DIR` (error message printed to `stderr`). |

---

## 3. Skill Verification Script: `skills/<eco>/<name>/scripts/verify.py`

### CLI Signature
```bash
python skills/<eco>/<name>/scripts/verify.py [TARGET_DIR] [--format {text,json}] [--json] [--exclude PATTERN]... [--severity {all,error}] [--quiet]
```

| Argument / Flag | Default | Description |
| :--- | :--- | :--- |
| `TARGET_DIR` | `.` | Path to the migrated repository or subdirectory to verify. |
| `--format` | `text` | Output format: human-readable `text` or machine-readable `json` (see [docs/scanner-schema.md](../docs/scanner-schema.md)). Overrides `--json` when both are provided. |
| `--json` | `False` | Alias for `--format json` (kept for backwards compatibility). |
| `--exclude` | `[]` | Repeatable directory name or glob pattern to exclude from verification. |
| `--severity` | `all` | Filter reported findings by severity (`all` or `error`). |
| `--quiet` | `False` | Suppress report output on `stdout` while preserving exit codes. |

### Exit Codes
| Code | Meaning |
| :--- | :--- |
| `0` | **PASS** — Zero `error`-severity findings remain (advisory `warning` findings are allowed). |
| `1` | **FAIL** — One or more `error`-severity deprecated patterns remain. |
| `2` | Invalid or missing `TARGET_DIR` (error message printed to `stderr`). |

---

## 4. Standard Rule Behavior Contract
- Both `detect.py` and `verify.py` **must be read-only** (never mutate target files).
- Both **must ignore** standard generated/dependency/cache directories: `.git`, `node_modules`, `.venv`, `venv`, `__pycache__`, `dist`, `build`, `.next`, `.pytest_cache`, `.mypy_cache`, `.ruff_cache`, `.tox`, `.turbo`, `coverage`, `out`, `.svelte-kit`, plus any patterns passed via `--exclude`.
- Both **must scan only** ecosystem-appropriate extensions (e.g., `.py` for Python skills; `.js`, `.jsx`, `.ts`, `.tsx`, `.mjs`, `.cjs` for JS/TS skills).
- Both **must handle UTF-8** with `errors="ignore"` fallback so binary-ish or legacy-encoded files never crash a scan.

## 5. Future Interfaces (v0.2 – v0.3)
- **Static Catalog Feed (v0.2):** `https://<pages-url>/catalog.json` (read-only static JSON).
- **Optional AST Sub-command (v0.3):** `--engine {regex,ast-grep,libcst}` flag on `detect.py` / `verify.py`.
- **Dry-run Codemod Wrapper (v0.3):** `scripts/codemod.py --dry-run` outputting unified diffs.
