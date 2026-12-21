#!/usr/bin/env python3
"""Read-only template detector. Replace RULES and EXTENSIONS when copying."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
import re
import sys

SKILL_NAME = "example-migration"
IGNORE_DIRS = {".git", "node_modules", ".venv", "venv", "__pycache__", "dist", "build", ".next"}
EXTENSIONS = {".py"}

# Each rule: (rule_id, severity, regex, message, replacement)
RULES: list[tuple[str, str, re.Pattern[str], str, str]] = [
    (
        "EX-001",
        "error",
        re.compile(r"\bDEPRECATED_EXAMPLE_API\b"),
        "Replace DEPRECATED_EXAMPLE_API with the v2 equivalent.",
        "Use NEW_EXAMPLE_API instead.",
    ),
]


def scan_target(target: Path) -> tuple[int, list[dict[str, object]]]:
    files_scanned = 0
    findings: list[dict[str, object]] = []
    for path in sorted(target.rglob("*")):
        if any(part in IGNORE_DIRS for part in path.relative_to(target).parts):
            continue
        if not path.is_file() or path.suffix not in EXTENSIONS:
            continue
        files_scanned += 1
        rel = path.relative_to(target).as_posix()
        text = path.read_text(encoding="utf-8", errors="ignore")
        for line_no, line in enumerate(text.splitlines(), start=1):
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
    parser.add_argument("--json", action="store_true", help="Emit JSON report to stdout")
    args = parser.parse_args(argv)

    target = Path(args.target)
    if not target.is_dir():
        print(f"Error: target directory not found: {target}", file=sys.stderr)
        return 2

    files_scanned, findings = scan_target(target)
    emit_report(target, files_scanned, findings, args.json)
    return 1 if findings else 0


if __name__ == "__main__":
    raise SystemExit(main())
