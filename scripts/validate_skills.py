#!/usr/bin/env python3
"""Zero-dependency validator for agent-migrations skills."""

from __future__ import annotations

import argparse
import ast
from datetime import date
from pathlib import Path
import re
import sys

KEBAB_RE = re.compile(r"^[a-z0-9]+(-[a-z0-9]+)*$")
FENCED_CODE_RE = re.compile(r"(```|~~~).*?\1", re.DOTALL)
INLINE_CODE_RE = re.compile(r"`[^`\n]*`")
LINK_RE = re.compile(r"\[[^\]]+\]\(([^)]+)\)")
BRANCH_WARNING_RE = re.compile(
    r"\bnew\s+(?:git\s+)?branch\b|\bgit\s+(?:checkout\s+-b|switch\s+(?:-c|--create))\b",
    re.IGNORECASE,
)
REQUIRED_FILES = (
    "scripts/detect.py",
    "scripts/verify.py",
    "references/breaking-changes.md",
    "references/gotchas.md",
)
REQUIRED_METADATA = (
    "ecosystem",
    "from_version",
    "to_version",
    "risk_level",
    "last_verified",
)
PHASE_CHECKS = (
    ("preflight/detect", ("preflight", "detect")),
    ("codemod", ("codemod",)),
    ("checklist/manual", ("checklist", "manual")),
    ("verification", ("verif",)),
)
MAX_SKILL_LINES = 200
MAX_NAME_LEN = 64
MAX_DESC_LEN = 1024
MAX_COMPAT_LEN = 500
FORBIDDEN_IMPORTS = {"subprocess", "urllib", "http", "socket", "requests", "httpx", "shutil"}
FORBIDDEN_CALLS = {"eval", "exec", "__import__"}


def _check_script_safety(tree: ast.AST, skill_dir: Path, filename: str) -> list[str]:
    """Reject forbidden network/subprocess/destructive imports and dynamic eval calls."""
    errors: list[str] = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                top_level = alias.name.split(".", 1)[0]
                if top_level in FORBIDDEN_IMPORTS:
                    errors.append(
                        f"{skill_dir}: forbidden import '{alias.name}' in {filename}:{node.lineno}"
                    )
        elif isinstance(node, ast.ImportFrom) and node.module:
            top_level = node.module.split(".", 1)[0]
            if top_level in FORBIDDEN_IMPORTS:
                errors.append(
                    f"{skill_dir}: forbidden import from '{node.module}' in {filename}:{node.lineno}"
                )
        elif isinstance(node, ast.Call):
            if isinstance(node.func, ast.Name) and node.func.id in FORBIDDEN_CALLS:
                errors.append(
                    f"{skill_dir}: forbidden call '{node.func.id}()' in {filename}:{node.lineno}"
                )
    return errors


def _extract_link_targets(markdown_body: str) -> list[str]:
    """Return raw link targets from Markdown outside fenced and inline code spans."""
    cleaned = FENCED_CODE_RE.sub("", markdown_body)
    cleaned = INLINE_CODE_RE.sub("", cleaned)
    targets: list[str] = []
    for match in LINK_RE.finditer(cleaned):
        raw = match.group(1).strip()
        if not raw:
            continue
        # Strip optional title ("..." or '...') after whitespace.
        raw = re.split(r'\s+["\']', raw, maxsplit=1)[0].strip()
        # Strip angle brackets used for paths with spaces.
        if raw.startswith("<") and raw.endswith(">"):
            raw = raw[1:-1].strip()
        # Strip fragment and query string.
        raw = raw.split("#", 1)[0].split("?", 1)[0].strip()
        if raw:
            targets.append(raw)
    return targets


FORBIDDEN_TOP_LEVEL_MODULES = {"skills", "scripts"}


def _check_self_containment(tree: ast.AST, skill_dir: Path, filename: str) -> list[str]:
    """Reject cross-directory relative imports or repo-level module imports."""
    errors: list[str] = []
    for node in ast.walk(tree):
        if isinstance(node, ast.ImportFrom):
            if node.level > 0:
                errors.append(
                    f"{skill_dir}: forbidden relative import in {filename}:{node.lineno} (skills must be self-contained)"
                )
            elif node.module and node.module.split(".", 1)[0] in FORBIDDEN_TOP_LEVEL_MODULES:
                errors.append(
                    f"{skill_dir}: cross-directory import from '{node.module}' in {filename}:{node.lineno}"
                )
        elif isinstance(node, ast.Import):
            for alias in node.names:
                if alias.name.split(".", 1)[0] in FORBIDDEN_TOP_LEVEL_MODULES:
                    errors.append(
                        f"{skill_dir}: cross-directory import '{alias.name}' in {filename}:{node.lineno}"
                    )
    return errors


def _unquote(value: str) -> str:
    value = value.strip()
    if len(value) >= 2 and value[0] == value[-1] and value[0] in ("'", '"'):
        return value[1:-1]
    return value


def parse_frontmatter(text: str) -> tuple[dict[str, object], str]:
    """Parse YAML-subset frontmatter (scalars + single-level nested mappings)."""
    # shortcut: handles top-level scalars and 1-level maps only; upgrade to PyYAML if skills need lists/multiline scalars
    lines = text.splitlines()
    if not lines or lines[0].strip() != "---":
        raise ValueError("Missing opening YAML frontmatter delimiter '---'")
    end_idx = next((i for i in range(1, len(lines)) if lines[i].strip() == "---"), None)
    if end_idx is None:
        raise ValueError("Missing closing YAML frontmatter delimiter '---'")

    data: dict[str, object] = {}
    current_map: str | None = None

    for raw_line in lines[1:end_idx]:
        if not raw_line.strip() or raw_line.lstrip().startswith("#"):
            continue
        indent = len(raw_line) - len(raw_line.lstrip(" "))
        if ":" not in raw_line:
            raise ValueError(f"Invalid frontmatter line: {raw_line!r}")
        key, value = raw_line.split(":", 1)
        key = key.strip()
        value = value.strip()

        if indent == 0:
            if key in data:
                raise ValueError(f"Duplicate frontmatter key: {key!r}")
            if value == "":
                data[key] = {}
                current_map = key
            else:
                data[key] = _unquote(value)
                current_map = None
        elif current_map is not None and isinstance(data[current_map], dict):
            if key in data[current_map]:
                raise ValueError(f"Duplicate frontmatter key in {current_map!r}: {key!r}")
            data[current_map][key] = _unquote(value)
        else:
            raise ValueError(f"Unexpected indented line in frontmatter: {raw_line!r}")

    body = "\n".join(lines[end_idx + 1 :])
    return data, body


def _validate_document(skill_dir: Path, errors: list[str]) -> tuple[dict[str, object], str] | None:
    """Check SKILL.md and return the parsed document for migration-specific checks."""
    skill_md = skill_dir / "SKILL.md"
    if not skill_md.is_file():
        errors.append(f"{skill_dir}: missing SKILL.md")
        return None

    try:
        text = skill_md.read_text(encoding="utf-8")
    except UnicodeDecodeError as exc:
        errors.append(f"{skill_dir}: SKILL.md is not valid UTF-8: {exc.reason}")
        return None
    line_count = len(text.splitlines())
    if line_count > MAX_SKILL_LINES:
        errors.append(f"{skill_dir}: SKILL.md has {line_count} lines (max {MAX_SKILL_LINES})")

    try:
        meta, body = parse_frontmatter(text)
    except ValueError as exc:
        errors.append(f"{skill_dir}: invalid frontmatter: {exc}")
        return None

    name = meta.get("name")
    if not isinstance(name, str) or not name:
        errors.append(f"{skill_dir}: missing required frontmatter field 'name'")
    else:
        if len(name) > MAX_NAME_LEN or not KEBAB_RE.match(name):
            errors.append(f"{skill_dir}: 'name' must be kebab-case <= {MAX_NAME_LEN} chars (got {name!r})")
        if skill_dir.name != "_template" and name != skill_dir.name:
            errors.append(f"{skill_dir}: 'name' ({name!r}) does not match folder name ({skill_dir.name!r})")

    description = meta.get("description")
    if not isinstance(description, str) or not description.strip():
        errors.append(f"{skill_dir}: missing required frontmatter field 'description'")
    elif len(description) > MAX_DESC_LEN:
        errors.append(f"{skill_dir}: 'description' exceeds {MAX_DESC_LEN} chars")

    skill_root = skill_dir.resolve()
    for target in _extract_link_targets(body):
        if target.startswith(("http://", "https://", "mailto:")):
            continue
        resolved = (skill_dir / target).resolve()
        try:
            resolved.relative_to(skill_root)
        except ValueError:
            errors.append(f"{skill_dir}: relative link '{target}' escapes skill directory")
            continue
        if not resolved.exists():
            errors.append(f"{skill_dir}: broken relative link '{target}' in SKILL.md")

    return meta, body


def validate_meta_skill(skill_dir: Path) -> list[str]:
    """Validate a standalone guide without requiring migration scripts or phases."""
    errors: list[str] = []
    _validate_document(skill_dir, errors)
    return errors


def validate_skill(skill_dir: Path) -> list[str]:
    """Validate a migration skill directory and return a list of error messages."""
    errors: list[str] = []
    document = _validate_document(skill_dir, errors)
    if document is None:
        return errors
    meta, body = document

    if "compatibility" in meta:
        compatibility = meta.get("compatibility")
        if not isinstance(compatibility, str):
            errors.append(f"{skill_dir}: 'compatibility' must be a string")
        elif len(compatibility) > MAX_COMPAT_LEN:
            errors.append(f"{skill_dir}: 'compatibility' exceeds {MAX_COMPAT_LEN} chars")

    skill_meta = meta.get("metadata")
    if not isinstance(skill_meta, dict):
        errors.append(f"{skill_dir}: missing required frontmatter mapping 'metadata'")
    else:
        for req_key in REQUIRED_METADATA:
            val = skill_meta.get(req_key)
            if not isinstance(val, str) or not val.strip():
                errors.append(f"{skill_dir}: missing required metadata.{req_key}")

        risk = skill_meta.get("risk_level")
        if risk and risk not in ("low", "medium", "high"):
            errors.append(f"{skill_dir}: metadata.risk_level must be low, medium, or high")
        verified = skill_meta.get("last_verified")
        if isinstance(verified, str) and verified:
            try:
                if date.fromisoformat(verified).isoformat() != verified:
                    raise ValueError
            except ValueError:
                errors.append(f"{skill_dir}: metadata.last_verified must be a valid YYYY-MM-DD date")

    if not BRANCH_WARNING_RE.search(body):
        errors.append(f"{skill_dir}: SKILL.md must mention creating a new Git branch before modifying files")

    headings = [line.lower() for line in body.splitlines() if line.lstrip().startswith("#")]
    for label, keywords in PHASE_CHECKS:
        if not any(any(kw in h for kw in keywords) for h in headings):
            errors.append(f"{skill_dir}: missing required section heading for phase '{label}'")

    for rel_path in REQUIRED_FILES:
        if not (skill_dir / rel_path).is_file():
            errors.append(f"{skill_dir}: missing required file '{rel_path}'")

    scripts_dir = skill_dir / "scripts"
    if scripts_dir.is_dir():
        for py_file in sorted(scripts_dir.glob("*.py")):
            try:
                tree = ast.parse(py_file.read_bytes(), filename=str(py_file))
                # Parsing alone accepts invalid constructs such as a top-level return.
                compile(tree, str(py_file), "exec")
                errors.extend(_check_script_safety(tree, skill_dir, py_file.name))
                errors.extend(_check_self_containment(tree, skill_dir, py_file.name))
            except SyntaxError as exc:
                errors.append(f"{skill_dir}: Python syntax error in {py_file.name}: {exc.msg}")

    return errors


def validate_repo(skills_root: Path, include_template: bool = False) -> list[str]:
    """Validate top-level meta-skills and migration skills grouped by ecosystem."""
    if not skills_root.is_dir():
        return [f"Skills directory not found: {skills_root}"]

    errors: list[str] = []
    if include_template and (skills_root / "_template").is_dir():
        errors.extend(validate_skill(skills_root / "_template"))

    for eco_dir in sorted(skills_root.iterdir()):
        if not eco_dir.is_dir() or eco_dir.name.startswith("_"):
            continue
        if (eco_dir / "SKILL.md").is_file():
            errors.extend(validate_meta_skill(eco_dir))
            continue
        for skill_dir in sorted(eco_dir.iterdir()):
            if skill_dir.is_dir() and not skill_dir.name.startswith("_"):
                errors.extend(validate_skill(skill_dir))

    return errors


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Validate agent-migrations skills.")
    parser.add_argument("--skills-dir", default="skills", help="Root skills directory (default: skills)")
    parser.add_argument("--include-template", action="store_true", help="Also validate skills/_template")
    args = parser.parse_args(argv)

    errors = validate_repo(Path(args.skills_dir), include_template=args.include_template)
    if errors:
        for err in errors:
            print(f"ERROR: {err}", file=sys.stderr)
        print(f"Validation failed with {len(errors)} error(s).", file=sys.stderr)
        return 1

    print("OK: all skills passed validation.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
