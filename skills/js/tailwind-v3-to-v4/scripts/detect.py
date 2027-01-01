#!/usr/bin/env python3
"""Find Tailwind CSS 3.x patterns to review for a 4.x upgrade."""

from __future__ import annotations

import argparse
from bisect import bisect_right
from collections.abc import Iterator
import fnmatch
import json
from pathlib import Path
import re
import sys

SKILL_NAME = "tailwind-v3-to-v4"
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
EXTENSIONS = {".css", ".js", ".jsx", ".ts", ".tsx", ".cjs", ".mjs"}

# Match complete directives, config filenames or individual utilities.
RULES: list[tuple[str, str, re.Pattern[str], str, str]] = [
    (
        "TW4-001", "error", re.compile(r"@tailwind\s+(?:base|components|utilities)"),
        "The v3 layer directives have been removed.",
        'Replace the group with one @import "tailwindcss"; in the entry stylesheet.',
    ),
    (
        "TW4-002", "warning", re.compile(r"tailwind\.config\.[cm]?[jt]s"),
        "Tailwind v4 no longer discovers the JS configuration automatically.",
        "Move theme.extend tokens to @theme or check the explicit @config path.",
    ),
    (
        "TW4-003", "error", re.compile(r"flex-(?:grow|shrink)(?:-0)?"),
        "Tailwind v4 removed the old flex growth and shrinkage names.",
        "Remove the flex- prefix and keep any -0 suffix.",
    ),
    (
        "TW4-004", "error", re.compile(r"overflow-ellipsis"),
        "The old ellipsis utility has been removed.",
        "Use text-ellipsis.",
    ),
    (
        "TW4-005", "error", re.compile(r"(?:bg|text|border|divide|ring|placeholder)-opacity-(?:\d+|\[.+\])"),
        "Separate color opacity utilities have been removed.",
        "Put the opacity on the matching color, for example bg-brand/50.",
    ),
    (
        "TW4-006", "warning", re.compile(r"shadow-sm"),
        "The shadow scale changed in v4.",
        "Use shadow-xs to retain the old shadow-sm appearance.",
    ),
    (
        "TW4-007", "warning", re.compile(r"outline-none"),
        "outline-none now removes the outline entirely.",
        "Use outline-hidden to retain the old forced-colors behavior.",
    ),
    (
        "TW4-008", "warning", re.compile(r"ring"),
        "The default ring is now 1px and uses currentColor.",
        "Use ring-3 and choose an explicit ring color to preserve the old look.",
    ),
]

# Consume strings as units so examples in prose and comment markers inside URLs
# do not become code. Preserve offsets for multiline class values and directives.
_STRING = r'''"(?:\\.|[^"\\])*"|'(?:\\.|[^'\\])*'|`(?:\\.|[^`\\])*`'''
_BLOCK = r"/\*.*?(?:\*/|\Z)"
_JS = re.compile(rf"{_BLOCK}|//[^\n]*|{_STRING}", re.S)
_CSS = re.compile(rf"{_BLOCK}|{_STRING}", re.S)
_CLASS = re.compile(r"(?<![\w$-])(?:className|class)\s*[:=](?:\s*\{)?\s*\Z")
_DIRECTIVE = re.compile(r"@tailwind\s+[\w-]+(?=\s*(?:;|\Z))|@apply\s+([^;}]+)")


def _utilities(value: str, start: int) -> Iterator[tuple[int, str]]:
    for token in re.finditer(r"\S+", value):
        # Check the base utility, preserving the source position of its variants.
        name = token.group().rsplit(":", 1)[-1].removeprefix("!").removesuffix("!")
        yield start + token.start(), name


def _candidates(path: Path, text: str) -> Iterator[tuple[int, str]]:
    if path.suffix.lower() == ".css":
        code = _CSS.sub(lambda m: " " * len(m[0]), text)
        for match in _DIRECTIVE.finditer(code):
            if match[1] is None:
                yield match.start(), match[0]
            else:
                yield from _utilities(match[1], match.start(1))
        return

    if path.name.startswith("tailwind.config."):
        # A config can still be valid via @config. Anchor the advisory at the
        # theme definition when possible, even when extend is on another line.
        code = _JS.sub(lambda m: " " * len(m[0]), text)
        theme = re.search(r"\btheme\s*:\s*\{", code)
        yield (theme.start() if theme else 0), path.name
        return

    end = 0
    for match in _JS.finditer(text):
        if not match[0].startswith("/") and _CLASS.search(text, end, match.start()):
            value = match[0][1:-1]
            if match[0][0] != "`" or "${" not in value:
                yield from _utilities(value, match.start() + 1)
        end = match.end()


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
        lines = text.split("\n")
        starts = [0] + [m.end() for m in re.finditer("\n", text)]
        seen = set()
        for offset, candidate in _candidates(path, text):
            for rule_id, severity, pattern, message, replacement in RULES:
                if rule_id == "TW4-002" and candidate != path.name:
                    continue
                if not pattern.fullmatch(candidate):
                    continue
                line_no = bisect_right(starts, offset)
                if (line_no, rule_id) in seen:
                    continue
                seen.add((line_no, rule_id))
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
