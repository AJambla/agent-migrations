#!/usr/bin/env python3
"""Read-only AST checks for FastAPI routes migrating to Pydantic v2."""

from __future__ import annotations

import argparse
import ast
import fnmatch
import json
from pathlib import Path
import re
import sys

SKILL_NAME = "fastapi-pydantic-v1-to-v2"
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

# Each tuple: (rule_id, severity, pattern on resolved symbol, message, replacement).
RULES: list[tuple[str, str, re.Pattern[str], str, str]] = [
    (
        "FAPI-001", "error", re.compile(r"^pydantic\.v1\.BaseModel$"),
        "Route model uses pydantic.v1; FastAPI >=0.128.0 no longer supports it.",
        "Use a Pydantic v2 BaseModel throughout the request/response model graph.",
    ),
    (
        "FAPI-002", "error", re.compile(r"^orm_mode$"),
        "A FastAPI response model still uses the Pydantic v1 orm_mode setting.",
        "Use model_config = ConfigDict(from_attributes=True) for attribute-based responses.",
    ),
    (
        "FAPI-003", "warning", re.compile(r"^fastapi(?:\.encoders)?\.jsonable_encoder$"),
        "Review a custom_encoder passed to FastAPI jsonable_encoder when encoding Pydantic models.",
        "For Pydantic v2 model fields use @field_serializer or @model_serializer; keep FastAPI encoders for appropriate non-model values.",
    ),
    (
        "FAPI-004", "error", re.compile(r"^pydantic(?:\.v1)?\.(?:validator|root_validator)$"),
        "A FastAPI route model uses a deprecated Pydantic v1 validator.",
        "Migrate to @field_validator or @model_validator and test endpoint validation/error behavior.",
    ),
]

ROUTE_METHODS = {"get", "post", "put", "patch", "delete", "head", "options", "trace", "api_route"}
MODEL_BASES = {"pydantic.BaseModel", "pydantic.v1.BaseModel"}


def _qualified(node: ast.AST, imports: dict[str, str]) -> str:
    if isinstance(node, ast.Name):
        return imports.get(node.id, node.id)
    if isinstance(node, ast.Attribute):
        return f"{_qualified(node.value, imports)}.{node.attr}"
    if isinstance(node, ast.Subscript):
        return _qualified(node.value, imports)
    return ""


def _imports(tree: ast.Module) -> dict[str, str]:
    imports: dict[str, str] = {}
    for node in tree.body:
        if isinstance(node, ast.Import):
            for alias in node.names:
                root = alias.name.split(".")[0]
                imports[alias.asname or root] = alias.name if alias.asname else root
        elif isinstance(node, ast.ImportFrom) and node.module and not node.level:
            for alias in node.names:
                imports[alias.asname or alias.name] = f"{node.module}.{alias.name}"
    return imports


def _assignments(node: ast.AST) -> tuple[list[ast.expr], ast.expr | None]:
    if isinstance(node, ast.Assign):
        return node.targets, node.value
    if isinstance(node, ast.AnnAssign):
        return [node.target], node.value
    return [], None


def _references(annotation: ast.expr | None, models: set[str]) -> set[str]:
    """Find same-module model references in literal or postponed annotations."""
    if annotation is None:
        return set()
    if isinstance(annotation, ast.Constant) and isinstance(annotation.value, str):
        try:
            annotation = ast.parse(annotation.value, mode="eval").body
        except SyntaxError:
            return set()
    return {n.id for n in ast.walk(annotation) if isinstance(n, ast.Name) and n.id in models}


def _model_closure(names: set[str], models: dict[str, ast.ClassDef]) -> set[str]:
    """Follow local base classes and field annotation references, not imports."""
    pending = list(names)
    visited: set[str] = set()
    while pending:
        name = pending.pop()
        if name in visited:
            continue
        visited.add(name)
        model = models[name]
        for base in model.bases:
            pending.extend(_references(base, set(models)) - visited)
        for field in model.body:
            if isinstance(field, ast.AnnAssign):
                pending.extend(_references(field.annotation, set(models)) - visited)
    return visited


def _scan_module(tree: ast.Module) -> list[tuple[int, int]]:
    imports = _imports(tree)
    route_instances: set[str] = set()
    candidates = {n.name: n for n in tree.body if isinstance(n, ast.ClassDef)}
    models: dict[str, ast.ClassDef] = {}
    for node in tree.body:
        targets, value = _assignments(node)
        if isinstance(value, ast.Call) and _qualified(value.func, imports) in {
            "fastapi.FastAPI", "fastapi.APIRouter", "fastapi.routing.APIRouter",
        }:
            route_instances.update(t.id for t in targets if isinstance(t, ast.Name))

    # A fixed point handles local inheritance independently of source order.
    while True:
        more = {
            name: node for name, node in candidates.items() if name not in models
            and any(
                _qualified(base, imports) in MODEL_BASES
                or _qualified(base, imports) in models
                for base in node.bases
            )
        }
        if not more:
            break
        models.update(more)

    response_models: set[str] = set()
    request_models: set[str] = set()
    for node in tree.body:
        if not isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            continue
        for dec in node.decorator_list:
            if not (
                isinstance(dec, ast.Call) and isinstance(dec.func, ast.Attribute)
                and dec.func.attr in ROUTE_METHODS and isinstance(dec.func.value, ast.Name)
                and dec.func.value.id in route_instances
            ):
                continue
            response = next((kw.value for kw in dec.keywords if kw.arg == "response_model"), node.returns)
            response_models.update(_references(response, set(models)))
            args = node.args
            parameters = [*args.posonlyargs, *args.args, *args.kwonlyargs]
            if args.vararg:
                parameters.append(args.vararg)
            if args.kwarg:
                parameters.append(args.kwarg)
            for arg in parameters:
                request_models.update(_references(arg.annotation, set(models)))

    response_models = _model_closure(response_models, models)
    route_models = _model_closure(request_models | response_models, models)
    hits: set[tuple[int, int]] = set()
    for name in route_models:
        model = models[name]
        for base in model.bases:
            if RULES[0][2].fullmatch(_qualified(base, imports)):
                hits.add((base.lineno, 0))
        for child in model.body:
            if isinstance(child, (ast.FunctionDef, ast.AsyncFunctionDef)):
                for dec in child.decorator_list:
                    func = dec.func if isinstance(dec, ast.Call) else dec
                    if RULES[3][2].fullmatch(_qualified(func, imports)):
                        hits.add((dec.lineno, 3))
            if name not in response_models:
                continue
            if isinstance(child, ast.ClassDef) and child.name == "Config":
                for conf in child.body:
                    targets, _ = _assignments(conf)
                    if any(isinstance(t, ast.Name) and RULES[1][2].fullmatch(t.id) for t in targets):
                        hits.add((conf.lineno, 1))
            targets, value = _assignments(child)
            if any(isinstance(t, ast.Name) and t.id == "model_config" for t in targets):
                if isinstance(value, ast.Call):
                    for kw in value.keywords:
                        if kw.arg and RULES[1][2].fullmatch(kw.arg):
                            hits.add((kw.lineno, 1))
                elif isinstance(value, ast.Dict):
                    for key in value.keys:
                        if isinstance(key, ast.Constant) and isinstance(key.value, str) and RULES[1][2].fullmatch(key.value):
                            hits.add((key.lineno, 1))

    # A custom encoder can be correct for non-model values; it is advisory.
    # Match FastAPI's imported function, including module/function aliases.
    for node in ast.walk(tree):
        if isinstance(node, ast.Call) and RULES[2][2].fullmatch(_qualified(node.func, imports)):
            for kw in node.keywords:
                if kw.arg == "custom_encoder" and not (
                    isinstance(kw.value, ast.Constant) and kw.value.value is None
                ):
                    hits.add((node.lineno, 2))
    return sorted(hits)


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
        try:
            tree = ast.parse(text, filename=rel)
        except SyntaxError as exc:
            print(f"Warning: skipping unparseable file {rel}: {exc}", file=sys.stderr)
            continue
        lines = text.splitlines()
        for line_no, index in _scan_module(tree):
            rule_id, severity, _, message, replacement = RULES[index]
            findings.append(
                {
                    "file": rel,
                    "line": line_no,
                    "rule_id": rule_id,
                    "severity": severity,
                    "message": message,
                    "replacement": replacement,
                    "snippet": lines[line_no - 1].strip()[:160],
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
