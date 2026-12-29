#!/usr/bin/env python3
"""Read-only detector for removed/deprecated React 18 APIs when upgrading to React 19."""

from __future__ import annotations

import argparse
import fnmatch
import json
from pathlib import Path
import re
import sys

SKILL_NAME = "react-18-to-19"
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
EXTENSIONS = {".js", ".jsx", ".ts", ".tsx", ".mjs", ".cjs"}

# Keep quoted strings for rules that match imports and JSX string refs.
_TOKENS = re.compile(
    r"""'(?:\\.|[^'\\\n])*'|"(?:\\.|[^"\\\n])*"|`(?:\\.|[^`\\])*`"""
    r"""|\\/|//[^\n]*|/\*.*?\*/""",
    re.DOTALL,
)


def _mask_comments(match: re.Match[str]) -> str:
    token = match.group()
    if token.startswith(("//", "/*")):
        # Retain line numbers and keep identifiers on either side of a comment separate.
        return " " + "\n" * token.count("\n")
    return token


RULES: list[tuple[str, str, re.Pattern[str], str, str]] = [
    (
        "R19-001",
        "error",
        re.compile(r"\bReactDOM\.render\s*\("),
        "ReactDOM.render was removed in React 19.",
        "Use createRoot(container).render(<App />) from 'react-dom/client'.",
    ),
    (
        "R19-002",
        "error",
        re.compile(r"\bReactDOM\.hydrate\s*\("),
        "ReactDOM.hydrate was removed in React 19.",
        "Use hydrateRoot(container, <App />) from 'react-dom/client'.",
    ),
    (
        "R19-003",
        "error",
        re.compile(r"\bunmountComponentAtNode\s*\("),
        "unmountComponentAtNode was removed in React 19.",
        "Store the root from createRoot(...) and call root.unmount().",
    ),
    (
        "R19-004",
        "error",
        re.compile(r"\bfindDOMNode\s*\("),
        "findDOMNode was removed in React 19.",
        "Replace with a React ref attached directly to the DOM element.",
    ),
    (
        "R19-005",
        "error",
        re.compile(r"\buseFormState\b"),
        "useFormState was renamed to useActionState in React 19.",
        "Import { useActionState } from 'react' instead of useFormState from 'react-dom'.",
    ),
    (
        "R19-006",
        "warning",
        re.compile(r"\.defaultProps\s*="),
        "defaultProps on function components was removed in React 19.",
        "Use ES default function parameter values instead.",
    ),
    (
        "R19-007",
        "warning",
        re.compile(r"\.propTypes\s*="),
        "propTypes are ignored in React 19.",
        "Replace with TypeScript types or another static type checker.",
    ),
    (
        "R19-008",
        "warning",
        re.compile(r"\b(contextTypes|childContextTypes)\b"),
        "Legacy Context API was removed in React 19.",
        "Migrate to React.createContext / useContext.",
    ),
    (
        "R19-009",
        "warning",
        re.compile(r"\bforwardRef\s*\("),
        "forwardRef is deprecated in React 19 (still works during transition).",
        "Accept ref directly as a regular prop on function components.",
    ),
    (
        "R19-010",
        "warning",
        re.compile(r"['\"]react-test-renderer['\"]"),
        "react-test-renderer is deprecated in React 19.",
        "Migrate tests to @testing-library/react.",
    ),
    (
        "R19-011",
        "error",
        re.compile(r"""(\bref\s*=\s*["']|\bthis\.refs\.)"""),
        "String refs and legacy this.refs were removed in React 19.",
        "Replace string refs with callback refs or createRef()/useRef().",
    ),
]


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
        raw_lines = text.split("\n")
        code = _TOKENS.sub(_mask_comments, text)
        for line_no, line in enumerate(code.split("\n"), start=1):
            for rule_id, severity, pattern, message, replacement in RULES:
                if pattern.search(line):
                    findings.append(
                        {
                            "file": rel,
                            "line": line_no,
                            "rule_id": rule_id,
                            "severity": severity,
                            "message": message,
                            "replacement": replacement,
                            "snippet": raw_lines[line_no - 1].strip()[:160],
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
