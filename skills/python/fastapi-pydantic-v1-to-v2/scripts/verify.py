#!/usr/bin/env python3
"""Verify FastAPI migration: zero error-severity findings required."""

from __future__ import annotations

import argparse
import importlib.util
from pathlib import Path
import sys


def _load_detect():
    detect_path = Path(__file__).resolve().with_name("detect.py")
    module_name = f"_agent_migrations_detect_{detect_path.parent.parent.name.replace('-', '_')}"
    spec = importlib.util.spec_from_file_location(module_name, detect_path)
    if spec is None or spec.loader is None:
        raise ImportError(f"Could not load detector from {detect_path}")
    module = importlib.util.module_from_spec(spec)
    previous = sys.dont_write_bytecode
    try:
        sys.dont_write_bytecode = True
        spec.loader.exec_module(module)
    finally:
        sys.dont_write_bytecode = previous
    return module


_detect = _load_detect()
SKILL_NAME = _detect.SKILL_NAME
emit_report = _detect.emit_report
scan_target = _detect.scan_target


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=f"Verify migration completion for {SKILL_NAME}.")
    parser.add_argument("target", nargs="?", default=".", help="Target directory to verify")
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
    has_errors = any(f["severity"] == "error" for f in findings)
    return 1 if has_errors else 0


if __name__ == "__main__":
    raise SystemExit(main())
