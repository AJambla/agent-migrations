#!/usr/bin/env python3
"""Repository hygiene checks: SHA-pinned workflows, README skill sync, clean tree."""

from __future__ import annotations

import argparse
from pathlib import Path
import re
import subprocess
import sys

USES_RE = re.compile(r"^\s*(?:-\s*)?uses:\s*['\"]?([^'\"\s#]+)['\"]?")
SHA_REF_RE = re.compile(r"^[^@\s]+@[0-9a-f]{40}$")
README_SKILL_LINK_RE = re.compile(r"\(skills/([a-z0-9_-]+)/([a-z0-9-]+)/SKILL\.md\)")


def check_workflow_pins(root: Path) -> list[str]:
    """Ensure every external GitHub Action in .github/workflows/*.yml is pinned to a 40-char SHA."""
    errors: list[str] = []
    wf_dir = root / ".github" / "workflows"
    if not wf_dir.is_dir():
        return errors

    for wf in sorted(wf_dir.glob("*.yml")) + sorted(wf_dir.glob("*.yaml")):
        for lineno, line in enumerate(wf.read_text(encoding="utf-8").splitlines(), start=1):
            stripped = line.lstrip()
            if stripped.startswith("#"):
                continue
            match = USES_RE.match(line)
            if not match:
                continue
            ref = match.group(1)
            # Local composite actions (./...) and docker:// refs are exempt from SHA pin syntax
            if ref.startswith("./") or ref.startswith("docker://"):
                continue
            if not SHA_REF_RE.match(ref):
                rel = wf.relative_to(root).as_posix()
                errors.append(
                    f"{rel}:{lineno}: action '{ref}' is not pinned to a 40-character commit SHA"
                )
    return errors


def discover_skills(root: Path) -> set[tuple[str, str]]:
    """Return {(ecosystem, skill_name)} for all non-template skills under skills/."""
    skills_dir = root / "skills"
    found: set[tuple[str, str]] = set()
    if not skills_dir.is_dir():
        return found

    for eco_dir in sorted(skills_dir.iterdir()):
        if not eco_dir.is_dir() or eco_dir.name.startswith("_"):
            continue
        for skill_dir in sorted(eco_dir.iterdir()):
            if skill_dir.is_dir() and not skill_dir.name.startswith("_") and (skill_dir / "SKILL.md").is_file():
                found.add((eco_dir.name, skill_dir.name))
    return found


def check_readme_skill_sync(root: Path) -> list[str]:
    """Ensure README.md links every shipped skill and contains no broken skill links."""
    errors: list[str] = []
    readme = root / "README.md"
    if not readme.is_file():
        return ["README.md is missing"]

    text = readme.read_text(encoding="utf-8")
    linked = set(README_SKILL_LINK_RE.findall(text))
    actual = discover_skills(root)

    for eco, name in sorted(actual - linked):
        errors.append(f"README.md: missing link to shipped skill skills/{eco}/{name}/SKILL.md")
    for eco, name in sorted(linked - actual):
        errors.append(f"README.md: links to missing skill skills/{eco}/{name}/SKILL.md")

    return errors


def git_status_snapshot(root: Path) -> str:
    """Return `git status --porcelain` output for clean-tree comparison."""
    proc = subprocess.run(
        ["git", "status", "--porcelain"],
        cwd=root,
        capture_output=True,
        text=True,
        check=True,
    )
    return proc.stdout


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Run repository hygiene checks.")
    parser.add_argument(
        "--root",
        type=Path,
        default=Path(__file__).resolve().parent.parent,
        help="Repository root directory.",
    )
    parser.add_argument(
        "--clean-tree",
        action="store_true",
        help="Assert git status --porcelain is empty.",
    )
    args = parser.parse_args(argv)
    root = args.root.resolve()

    errors: list[str] = []
    errors.extend(check_workflow_pins(root))
    errors.extend(check_readme_skill_sync(root))

    if args.clean_tree:
        status = git_status_snapshot(root)
        if status.strip():
            errors.append(f"Working tree is not clean:\n{status.rstrip()}")

    if errors:
        for err in errors:
            print(f"ERROR: {err}", file=sys.stderr)
        return 1

    skill_count = len(discover_skills(root))
    print(f"OK: workflow pins verified, README synced ({skill_count} skills).")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
