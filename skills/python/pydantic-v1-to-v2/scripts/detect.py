#!/usr/bin/env python3
"""Read-only detector for deprecated Pydantic v1 APIs."""

from __future__ import annotations

import argparse
import ast
import fnmatch
import io
import json
from pathlib import Path
import re
import sys
import tokenize

SKILL_NAME = "pydantic-v1-to-v2"
IGNORE_DIRS = {
    ".git",
    "node_modules",
    ".venv",
    "venv",
    "__pycache__",
    "dist",
    "build",
    ".next",
    ".pytest_cache",
    ".mypy_cache",
    ".ruff_cache",
    ".tox",
    ".turbo",
    "coverage",
    "out",
    ".svelte-kit",
}
EXTENSIONS = {".py"}

# shortcut: regex line scanner may match comments/strings or non-Pydantic .dict()/.json(); upgrade to libcst/ast-grep in v0.3
RULES: list[tuple[str, str, re.Pattern[str], str, str]] = [
    (
        "PYD-001",
        "error",
        re.compile(r"^\s*@validator\s*\("),
        "Pydantic v1 @validator is deprecated in v2.",
        "Replace with @field_validator(...) and @classmethod.",
    ),
    (
        "PYD-002",
        "error",
        re.compile(r"^\s*@root_validator\b"),
        "Pydantic v1 @root_validator is deprecated in v2.",
        "Replace with @model_validator(mode='before'|'after').",
    ),
    (
        "PYD-003",
        "error",
        re.compile(r"\.dict\s*\("),
        "Model .dict() is deprecated in Pydantic v2.",
        "Replace with .model_dump(...).",
    ),
    (
        "PYD-004",
        "error",
        re.compile(r"\.json\s*\("),
        "Model .json() is deprecated in Pydantic v2 (verify this is not requests/httpx .json()).",
        "Replace Pydantic model .json() with .model_dump_json(...).",
    ),
    (
        "PYD-005",
        "error",
        re.compile(r"\.parse_obj\s*\("),
        "Model .parse_obj() is deprecated in Pydantic v2.",
        "Replace with .model_validate(...).",
    ),
    (
        "PYD-006",
        "error",
        re.compile(r"\.parse_raw\s*\("),
        "Model .parse_raw() is deprecated in Pydantic v2.",
        "Replace with .model_validate_json(...).",
    ),
    (
        "PYD-007",
        "error",
        re.compile(r"^\s*from\s+pydantic\s+import\b.*\bBaseSettings\b"),
        "BaseSettings moved out of pydantic in v2.",
        "Install pydantic-settings and use: from pydantic_settings import BaseSettings.",
    ),
    (
        "PYD-008",
        "error",
        re.compile(r"^\s*class\s+Config\s*:"),
        "Inner class Config is deprecated in Pydantic v2.",
        "Replace with model_config = ConfigDict(...).",
    ),
    (
        "PYD-009",
        "warning",
        re.compile(r"\b__fields__\b"),
        "__fields__ is deprecated in Pydantic v2.",
        "Replace with model_fields.",
    ),
    (
        "PYD-010",
        "warning",
        re.compile(r"\borm_mode\s*=\s*True\b"),
        "orm_mode = True is deprecated in Pydantic v2.",
        "Use model_config = ConfigDict(from_attributes=True).",
    ),
    (
        "PYD-011",
        "error",
        re.compile(r"\.from_orm\s*\("),
        "Model .from_orm() is deprecated in Pydantic v2.",
        "Replace with .model_validate(..., from_attributes=True).",
    ),
    (
        "PYD-012",
        "error",
        re.compile(r"\.parse_file\s*\("),
        "Model .parse_file() is deprecated in Pydantic v2.",
        "Replace with .model_validate_json(Path(...).read_text()).",
    ),
    (
        "PYD-013",
        "error",
        re.compile(r"\.update_forward_refs\s*\("),
        "Model .update_forward_refs() is deprecated in Pydantic v2.",
        "Replace with .model_rebuild().",
    ),
    (
        "PYD-014",
        "warning",
        re.compile(r"\.schema(?:_json)?\s*\("),
        "Model .schema() / .schema_json() is deprecated in Pydantic v2.",
        "Replace with .model_json_schema().",
    ),
    (
        "PYD-015",
        "warning",
        re.compile(r"\.construct\s*\("),
        "Model .construct() is deprecated in Pydantic v2.",
        "Replace with .model_construct().",
    ),
    (
        "PYD-016",
        "warning",
        re.compile(r"\.copy\s*\("),
        "Model .copy() is deprecated in Pydantic v2 (verify this is not a dict/list/stdlib .copy()).",
        "Replace Pydantic model .copy() with .model_copy(...).",
    ),
]


def settings_import_lines(text: str) -> set[int] | None:
    """Return import statement lines, or fall back to line matching for invalid syntax."""
    try:
        tree = ast.parse(text)
    except SyntaxError:
        return None
    return {
        node.lineno
        for node in ast.walk(tree)
        if isinstance(node, ast.ImportFrom)
        and node.level == 0
        and node.module == "pydantic"
        and any(alias.name == "BaseSettings" for alias in node.names)
    }


def code_lines(text: str, raw_lines: list[str]) -> list[str]:
    """Return lines with comment text blanked out so regexes only see code.

    Falls back to the raw lines when the source cannot be tokenized.
    """
    lines = list(raw_lines)
    try:
        for tok in tokenize.generate_tokens(io.StringIO(text).readline):
            if tok.type == tokenize.COMMENT:
                row, col = tok.start
                if 0 < row <= len(lines):
                    line = lines[row - 1]
                    lines[row - 1] = line[:col] + " " * (len(line) - col)
    except (tokenize.TokenError, SyntaxError):
        return list(raw_lines)
    return lines


def _is_excluded(rel_path: Path, excludes: list[str]) -> bool:
    if not excludes:
        return False
    rel_posix = rel_path.as_posix()
    for raw in excludes:
        pattern = raw.replace("\\", "/").strip("/")
        if not pattern:
            continue
        if any(fnmatch.fnmatch(part, pattern) for part in rel_path.parts):
            return True
        if fnmatch.fnmatch(rel_posix, pattern) or fnmatch.fnmatch(rel_posix, f"{pattern}/*"):
            return True
        if rel_posix.startswith(f"{pattern}/"):
            return True
    return False


def scan_target(target: Path, excludes: list[str] | None = None) -> tuple[int, list[dict[str, object]]]:
    files_scanned = 0
    findings: list[dict[str, object]] = []
    exclude_patterns = excludes or []
    target_root = target.resolve()
    for path in sorted(target.rglob("*")):
        rel_path = path.relative_to(target)
        if any(part in IGNORE_DIRS for part in rel_path.parts):
            continue
        if _is_excluded(rel_path, exclude_patterns):
            continue
        if path.is_symlink():
            continue
        if not path.is_file() or path.suffix.lower() not in EXTENSIONS:
            continue
        try:
            path.resolve().relative_to(target_root)
            text = path.read_text(encoding="utf-8", errors="ignore")
        except (OSError, ValueError) as exc:
            print(f"Warning: skipping unreadable file {rel_path.as_posix()}: {exc}", file=sys.stderr)
            continue
        files_scanned += 1
        rel = rel_path.as_posix()
        settings_lines = settings_import_lines(text) if "BaseSettings" in text else set()
        raw_lines = text.splitlines()
        scanned_lines = code_lines(text, raw_lines)
        for line_no, (line, code) in enumerate(zip(raw_lines, scanned_lines), start=1):
            for rule_id, severity, pattern, message, replacement in RULES:
                if rule_id == "PYD-007" and settings_lines is not None:
                    matched = line_no in settings_lines
                else:
                    matched = bool(pattern.search(code))
                if matched:
                    findings.append(
                        {
                            "file": rel,
                            "line": line_no,
                            "rule_id": rule_id,
                            "severity": severity,
                            "message": message,
                            "replacement": replacement,
                            "snippet": line.strip()[:160],
                        }
                    )
    return files_scanned, findings


def emit_report(target: Path, files_scanned: int, findings: list[dict[str, object]], as_json: bool) -> None:
    errors = sum(1 for f in findings if f["severity"] == "error")
    warnings = sum(1 for f in findings if f["severity"] == "warning")
    files_with = len({f["file"] for f in findings})
    if as_json:
        payload = {
            "skill": SKILL_NAME,
            "target": str(target),
            "summary": {
                "files_scanned": files_scanned,
                "files_with_findings": files_with,
                "errors": errors,
                "warnings": warnings,
            },
            "findings": findings,
        }
        print(json.dumps(payload, indent=2))
        return
    for f in findings:
        level = "ERROR" if f["severity"] == "error" else "WARN "
        print(f"[{f['rule_id']}] {level} {f['file']}:{f['line']} — {f['message']}")
    print(f"Summary: {errors} error(s), {warnings} warning(s) across {files_with} file(s).")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=f"Detect deprecated patterns for {SKILL_NAME}.")
    parser.add_argument("target", nargs="?", default=".", help="Target directory to scan")
    parser.add_argument("--format", choices=("text", "json"), default=None, help="Output format (default: text)")
    parser.add_argument("--json", action="store_true", help="Alias for --format json")
    parser.add_argument(
        "--exclude",
        action="append",
        default=[],
        metavar="PATTERN",
        help="Exclude a directory name or glob pattern (repeatable)",
    )
    parser.add_argument(
        "--severity",
        choices=("all", "error"),
        default="all",
        help="Filter reported findings by severity (default: all)",
    )
    parser.add_argument(
        "--quiet",
        action="store_true",
        help="Suppress report output and rely on exit codes",
    )
    args = parser.parse_args(argv)

    target = Path(args.target)
    if not target.is_dir():
        print(f"Error: target directory not found: {target}", file=sys.stderr)
        return 2

    files_scanned, findings = scan_target(target, excludes=args.exclude)
    if args.severity == "error":
        findings = [f for f in findings if f["severity"] == "error"]
    if not args.quiet:
        emit_report(target, files_scanned, findings, args.json if args.format is None else args.format == "json")
    return 1 if findings else 0


if __name__ == "__main__":
    raise SystemExit(main())
