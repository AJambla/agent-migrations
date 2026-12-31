#!/usr/bin/env python3
"""Single-command local and CI validation gate for agent-migrations.

Runs the exact same checks as `.github/workflows/validate.yml`:
1. `scripts/validate_skills.py --include-template`
2. `scripts/check_repo.py`
3. `scripts/build_catalog.py` with JSON captured from stdout
4. `python -m unittest discover -s tests -v`
5. Optional `--clean-tree` verification that no check mutated the repository.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parent.parent


def _run(cmd: list[str]) -> int:
    return subprocess.run(cmd, cwd=ROOT).returncode


def _check_catalog() -> int:
    proc = subprocess.run(
        [sys.executable, "scripts/build_catalog.py"], cwd=ROOT, stdout=subprocess.PIPE
    )
    if proc.returncode:
        return proc.returncode
    try:
        catalog = json.loads(proc.stdout)
        if not isinstance(catalog, dict):
            raise ValueError("expected an object")
        for key in ("schema_version", "generated_at", "skills"):
            if key not in catalog:
                raise ValueError(f"missing {key}")
        if not isinstance(catalog["skills"], list):
            raise ValueError("skills must be an array")
        for index, skill in enumerate(catalog["skills"]):
            if not isinstance(skill, dict):
                raise ValueError(f"skills[{index}] must be an object")
            for key in ("id", "rule_count", "path"):
                if key not in skill:
                    raise ValueError(f"missing skills[{index}].{key}")
    except ValueError as exc:
        print(f"Invalid catalog JSON: {exc}", file=sys.stderr)
        return 1
    return 0


def _git_status() -> str:
    proc = subprocess.run(
        ["git", "status", "--porcelain"],
        cwd=ROOT,
        capture_output=True,
        text=True,
        check=True,
    )
    return proc.stdout


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Run all local/CI validation checks.")
    parser.add_argument(
        "--clean-tree",
        action="store_true",
        help="Fail if checks modify or create files in the working tree.",
    )
    args = parser.parse_args(argv)

    before = _git_status() if args.clean_tree else None

    steps = [
        ("Validate skill packages", lambda: _run([sys.executable, "scripts/validate_skills.py", "--include-template"])),
        ("Check workflow pins & README skill sync", lambda: _run([sys.executable, "scripts/check_repo.py"])),
        ("Validate catalog JSON", _check_catalog),
        ("Run unit & fixture tests", lambda: _run([sys.executable, "-W", "error::ResourceWarning", "-m", "unittest", "discover", "-s", "tests", "-v"])),
    ]

    for label, check in steps:
        print(f"\n==> {label}", flush=True)
        rc = check()
        if rc != 0:
            print(f"\nFAILED: {label} (exit {rc})", file=sys.stderr)
            return rc

    if args.clean_tree:
        after = _git_status()
        if after != before:
            print("\nFAILED: checks modified the working tree:", file=sys.stderr)
            print(after, file=sys.stderr)
            return 1
        print("\n==> Clean-tree check: OK (no files created or modified)")

    print("\nALL CHECKS PASSED")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
