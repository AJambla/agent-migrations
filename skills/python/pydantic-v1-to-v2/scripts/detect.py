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

# The default severity for PYD-004 applies unless all calls on a line look like HTTP.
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
    (
        "PYD-017",
        "warning",
        re.compile(r"\b\w+\s*:"),
        "A nullable field without a default is required in Pydantic v2.",
        "Add = None if callers should be able to omit this field.",
    ),
]


def _http_request(node: ast.expr | None) -> bool:
    if isinstance(node, ast.Await):
        node = node.value
    return (
        isinstance(node, ast.Call)
        and isinstance(node.func, ast.Attribute)
        and isinstance(node.func.value, ast.Name)
        and node.func.value.id in {"httpx", "requests"}
        and node.func.attr in {"get", "post", "put", "patch", "delete", "head", "options", "request"}
    )


class _JsonCalls(ast.NodeVisitor):
    """Track simple response assignments within a single block, without importing user code."""

    RESPONSE_NAMES = {"response", "resp"}

    def __init__(self) -> None:
        self.responses = self.RESPONSE_NAMES.copy()
        self.http_lines: set[int] = set()
        self.other_lines: set[int] = set()

    def _parameter_names(self, args: ast.arguments) -> set[str]:
        responses = self.RESPONSE_NAMES.copy()
        for arg in (*args.posonlyargs, *args.args, *args.kwonlyargs):
            if arg.annotation is None:
                continue
            annotation = ast.unparse(arg.annotation)
            if annotation in {"requests.Response", "httpx.Response"}:
                responses.add(arg.arg)
            else:
                responses.discard(arg.arg)
        return responses

    def generic_visit(self, node: ast.AST) -> None:
        # A binding in one branch or function must not affect its siblings.
        for field, value in ast.iter_fields(node):
            if isinstance(value, ast.AST):
                self.visit(value)
            elif isinstance(value, list):
                outer = self.responses
                if field == "body" and isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                    self.responses = self._parameter_names(node.args)
                elif field == "body" and isinstance(node, ast.ClassDef):
                    self.responses = self.RESPONSE_NAMES.copy()
                elif value and isinstance(value[0], ast.stmt):
                    self.responses = outer.copy()
                for item in value:
                    if isinstance(item, ast.AST):
                        self.visit(item)
                self.responses = outer

        if isinstance(node, (ast.Assign, ast.AnnAssign)):
            targets = node.targets if isinstance(node, ast.Assign) else [node.target]
            for target in targets:
                if not isinstance(target, ast.Name):
                    continue
                if _http_request(node.value):
                    self.responses.add(target.id)
                else:
                    self.responses.discard(target.id)

    def visit_Call(self, node: ast.Call) -> None:
        if isinstance(node.func, ast.Attribute) and node.func.attr == "json":
            receiver = node.func.value
            http = _http_request(receiver) or (
                isinstance(receiver, ast.Name) and receiver.id in self.responses
            )
            lines = self.http_lines if http else self.other_lines
            lines.add(node.func.end_lineno or node.lineno)
        self.generic_visit(node)


def _nullable(annotation: ast.expr) -> bool:
    if isinstance(annotation, ast.Subscript):
        return ast.unparse(annotation.value) in {"Optional", "typing.Optional"}
    if isinstance(annotation, ast.BinOp) and isinstance(annotation.op, ast.BitOr):
        return any(
            (isinstance(part, ast.Constant) and part.value is None) or _nullable(part)
            for part in (annotation.left, annotation.right)
        )
    return False


def _nullable_field_lines(tree: ast.Module) -> set[int]:
    bases = {"BaseModel", "BaseSettings", "pydantic.BaseModel", "pydantic.BaseSettings",
             "pydantic_settings.BaseSettings"}
    for statement in tree.body:
        if isinstance(statement, ast.ImportFrom):
            for alias in statement.names:
                name = alias.asname or alias.name
                if not statement.level and f"{statement.module}.{alias.name}" in bases:
                    bases.add(name)
                else:
                    bases.discard(name)
        elif isinstance(statement, ast.Import):
            for alias in statement.names:
                if alias.name == "pydantic" and alias.asname:
                    bases.update({f"{alias.asname}.BaseModel", f"{alias.asname}.BaseSettings"})
    return {
        field.lineno
        for model in ast.walk(tree)
        if isinstance(model, ast.ClassDef) and any(ast.unparse(base) in bases for base in model.bases)
        for field in model.body
        if isinstance(field, ast.AnnAssign) and isinstance(field.target, ast.Name)
        and not field.target.id.startswith("_") and field.value is None and _nullable(field.annotation)
    }


def _source_context(text: str) -> tuple[set[int] | None, set[int], set[int]]:
    """Keep the regex fallback for incomplete syntax, but require a model for PYD-017."""
    if "BaseSettings" not in text and ".json" not in text and "BaseModel" not in text:
        return set(), set(), set()
    try:
        tree = ast.parse(text)
    except (SyntaxError, RecursionError):
        return None, set(), set()
    settings = {
        node.lineno
        for node in ast.walk(tree)
        if isinstance(node, ast.ImportFrom)
        and node.level == 0
        and node.module == "pydantic"
        and any(alias.name == "BaseSettings" for alias in node.names)
    }
    calls = _JsonCalls()
    try:
        nullable_lines = _nullable_field_lines(tree)
        calls.visit(tree)
    except RecursionError:
        return settings, set(), set()
    return settings, calls.http_lines - calls.other_lines, nullable_lines


def code_lines(text: str, raw_lines: list[str]) -> list[str]:
    """Mask comments and string literals, including multiline docstrings.

    Falls back to the raw lines when the source cannot be tokenized.
    """
    lines = list(raw_lines)
    try:
        for tok in tokenize.generate_tokens(io.StringIO(text).readline):
            if tok.type not in (tokenize.COMMENT, tokenize.STRING):
                continue
            # Before Python 3.12 the tokenizer includes live expressions in f-string tokens.
            if tok.type == tokenize.STRING and re.match("(?i)r?f", tok.string):
                continue
            start, left = tok.start
            end, right = tok.end
            for row in range(start, end + 1):
                line = lines[row - 1]
                a = left if row == start else 0
                b = right if row == end else len(line)
                lines[row - 1] = line[:a] + " " * (b - a) + line[b:]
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
        settings_lines, http_lines, nullable_lines = _source_context(text)
        raw_lines = text.split("\n")
        scanned_lines = code_lines(text, raw_lines)
        for line_no, (line, code) in enumerate(zip(raw_lines, scanned_lines), start=1):
            for rule_id, severity, pattern, message, replacement in RULES:
                if rule_id == "PYD-017":
                    matched = line_no in nullable_lines and bool(pattern.search(code))
                elif rule_id == "PYD-007" and settings_lines is not None:
                    matched = line_no in settings_lines
                else:
                    matched = bool(pattern.search(code))
                if matched:
                    if rule_id == "PYD-004" and line_no in http_lines:
                        severity = "warning"
                        message = "Possible HTTP response .json() call. Check the receiver before migrating."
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
