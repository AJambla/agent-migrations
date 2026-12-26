#!/usr/bin/env python3
"""Build the registry catalog from validated skill packages."""

import argparse
import ast
import json
from pathlib import Path
import sys

if __package__:
    from .check_repo import discover_skills
    from .validate_skills import parse_frontmatter, validate_repo
else:
    from check_repo import discover_skills
    from validate_skills import parse_frontmatter, validate_repo

ROOT = Path(__file__).resolve().parent.parent


def count_rules(detector: Path) -> int:
    """Read the top-level RULES declaration without importing scanner code."""
    tree = ast.parse(detector.read_text(encoding="utf-8"), filename=str(detector))
    declarations = []
    for node in tree.body:
        if isinstance(node, ast.AnnAssign):
            targets = [node.target]
        elif isinstance(node, ast.Assign):
            targets = node.targets
        else:
            continue
        if any(isinstance(t, ast.Name) and t.id == "RULES" for t in targets):
            declarations.append(node.value)
    if len(declarations) != 1 or not isinstance(declarations[0], (ast.List, ast.Tuple)):
        raise ValueError(f"{detector}: expected one literal RULES list or tuple")
    return len(declarations[0].elts)


def build_catalog(root: Path) -> dict:
    errors = validate_repo(root / "skills")
    if errors:
        raise ValueError("\n".join(errors))

    skills = []
    for ecosystem, name in discover_skills(root):
        skill = root / "skills" / ecosystem / name
        frontmatter, _ = parse_frontmatter((skill / "SKILL.md").read_text(encoding="utf-8"))
        metadata = frontmatter["metadata"]
        if metadata["ecosystem"] != ecosystem:
            raise ValueError(f"{skill}: metadata.ecosystem must match the directory")
        skills.append({
            "id": f"{ecosystem}/{name}",
            "name": name,
            "ecosystem": ecosystem,
            "from_version": metadata["from_version"],
            "to_version": metadata["to_version"],
            "risk_level": metadata["risk_level"],
            "last_verified": metadata["last_verified"],
            "has_fixtures": (root / "fixtures" / name).is_dir(),
            "rule_count": count_rules(skill / "scripts/detect.py"),
            "path": skill.relative_to(root).as_posix(),
        })

    # Use the catalog's verification date so identical inputs yield identical bytes.
    latest = max((s["last_verified"] for s in skills), default="1970-01-01")
    return {
        "schema_version": "1.0",
        "generated_at": latest + "T00:00:00Z",
        "skills": sorted(skills, key=lambda skill: skill["id"]),
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, help="Write JSON to this file (default: stdout)")
    args = parser.parse_args()
    try:
        data = (json.dumps(build_catalog(ROOT), indent=2, ensure_ascii=False) + "\n").encode("utf-8")
        if args.output is None:
            sys.stdout.buffer.write(data)
        else:
            args.output.write_bytes(data)
    except (OSError, ValueError) as exc:
        parser.error(str(exc))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
