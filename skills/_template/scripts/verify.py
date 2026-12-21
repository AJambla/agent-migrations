#!/usr/bin/env python3
"""Read-only template verifier. Passes when zero error-severity findings remain."""

from __future__ import annotations

import argparse
from pathlib import Path
import sys

SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

from detect import SKILL_NAME, emit_report, scan_target  # noqa: E402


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
    args = parser.parse_args(argv)

    target = Path(args.target)
    if not target.is_dir():
        print(f"Error: target directory not found: {target}", file=sys.stderr)
        return 2

    files_scanned, findings = scan_target(target, excludes=args.exclude)
    emit_report(target, files_scanned, findings, args.json if args.format is None else args.format == "json")
    has_errors = any(f["severity"] == "error" for f in findings)
    return 1 if has_errors else 0


if __name__ == "__main__":
    raise SystemExit(main())
