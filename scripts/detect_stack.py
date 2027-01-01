#!/usr/bin/env python3
"""Recommend shipped migration skills from common dependency manifests."""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

if __name__ == "__main__":
    sys.dont_write_bytecode = True

try:
    import tomllib
except ImportError:  # Python 3.10
    tomllib = None

if __package__:
    from .build_catalog import ROOT, build_catalog
else:
    from build_catalog import ROOT, build_catalog

DEPENDENCY_RE = re.compile(r"^([A-Za-z0-9][A-Za-z0-9_.-]*)(?:\[[^]]*\])?(.*)$")
VERSION_RE = re.compile(r"^(==|~=|=|\^|~|>=|>|<|<=)?\s*v?(\d+(?:\.\d+)*)(?:\.(?:x|X|\*))?$")
SKILL_RE = re.compile(r"^(?P<package>.+?)-v?\d+(?:-\d+)*-to-v?\d+(?:-\d+)*$")
JS_PACKAGE_ALIASES = {"react": "react-dom", "tailwind": "tailwindcss", "nextjs": "next"}
LIMITATION = (
    "Only direct dependencies with simple versions or bounded single-major ranges are matched; URL, workspace, transitive, and OR ranges are not resolved. "
    "On Python 3.10, pyproject.toml support is limited to literal PEP 621 arrays and simple Poetry string declarations."
)


def dependency_parts(raw: str, ecosystem: str) -> tuple[str, str] | None:
    """Return a normalized package name and its local version specifier."""
    value = raw.split(";", 1)[0].strip()
    match = DEPENDENCY_RE.match(value)
    if match is None:
        return None
    name = match.group(1)
    if ecosystem == "python":
        name = re.sub(r"[-_.]+", "-", name).lower()
    return name, match.group(2).strip()


def version_prefix(spec: str) -> tuple[int, ...] | None:
    """Read a narrow version prefix without resolving package-manager ranges."""
    value = spec.strip()
    if not value or "||" in value or any(token in value for token in ("://", "workspace:")):
        return None
    pieces = [piece.strip() for piece in value.split(",")]
    if len(pieces) == 1:
        match = VERSION_RE.fullmatch(pieces[0])
        if match is None or match.group(1) in (">", ">=", "<", "<=", "!="):
            return None
        return tuple(int(part) for part in match.group(2).split("."))
    if len(pieces) != 2:
        return None
    lower = VERSION_RE.fullmatch(pieces[0])
    upper = VERSION_RE.fullmatch(pieces[1])
    if lower is not None and lower.group(1) == "<":
        lower, upper = upper, lower
    if lower is None or upper is None or lower.group(1) not in (">", ">=", "=", "==") or upper.group(1) != "<":
        return None
    lower_parts = tuple(int(part) for part in lower.group(2).split("."))
    upper_parts = tuple(int(part) for part in upper.group(2).split("."))
    if upper_parts[0] != lower_parts[0] + 1 or any(upper_parts[1:]):
        return None
    return lower_parts


def _fallback_pyproject_dependencies(text: str) -> list[str]:
    """Read literal dependency arrays and simple Poetry strings on Python 3.10.

    The supported subset shares Python token boundaries and ignores comments,
    quoted strings, and bracket continuation without implementing general TOML.
    """
    import io
    import tokenize

    section = ""
    values = []
    row = []
    stream = io.StringIO(text)
    try:
        for token in tokenize.generate_tokens(lambda: stream.readline().lstrip(" \t")):
            if token.type in (tokenize.COMMENT, tokenize.NL, tokenize.INDENT, tokenize.DEDENT):
                continue
            if token.type != tokenize.NEWLINE:
                row.append(token.string)
                continue
            parts, row = row, []
            if parts[:1] == ["["] and parts[-1:] == ["]"]:
                section = "".join(parts[1:-1])
            elif "=" in parts:
                equals = parts.index("=")
                key = "".join(parts[:equals])
                rhs = parts[equals + 1:]
                if (section == "project" and key == "dependencies") or section == "project.optional-dependencies":
                    if rhs[:1] != ["["] or rhs[-1:] != ["]"]:
                        raise ValueError("project.dependencies must be an array in pyproject.toml")
                    values.extend(item[1:-1] for item in rhs[1:-1] if item.startswith(("'", '"')))
                elif (
                    section == "tool.poetry.dependencies"
                    and key.lower() != "python"
                    and len(rhs) == 1
                    and rhs[0].startswith(("'", '"'))
                ):
                    values.append(key + " " + rhs[0][1:-1])
    except (tokenize.TokenError, IndentationError) as exc:
        raise ValueError("Could not read pyproject.toml") from exc
    return values


def parse_pyproject(path: Path) -> list[tuple[str, str]]:
    text = path.read_text(encoding="utf-8")
    if tomllib is None:
        raw = _fallback_pyproject_dependencies(text)
    else:
        data = tomllib.loads(text)
        project = data.get("project", {})
        if not isinstance(project, dict):
            raise ValueError("project must be a table in pyproject.toml")
        raw = project.get("dependencies", [])
        if not isinstance(raw, list) or any(not isinstance(item, str) for item in raw):
            raise ValueError("project.dependencies must be an array of strings in pyproject.toml")
        raw = list(raw)
        optional_dependencies = project.get("optional-dependencies", {})
        if not isinstance(optional_dependencies, dict):
            raise ValueError("project.optional-dependencies must be a table in pyproject.toml")
        for optional in optional_dependencies.values():
            if isinstance(optional, list):
                raw.extend(optional)
        tool = data.get("tool", {})
        poetry = tool.get("poetry", {}) if isinstance(tool, dict) else {}
        poetry = poetry.get("dependencies", {}) if isinstance(poetry, dict) else {}
        for name, constraint in poetry.items() if isinstance(poetry, dict) else ():
            if name.lower() == "python":
                continue
            if isinstance(constraint, str):
                raw.append(name + " " + constraint)
            elif isinstance(constraint, dict) and isinstance(constraint.get("version"), str):
                raw.append(name + " " + constraint["version"])
    results = []
    for item in raw:
        if isinstance(item, str):
            parts = dependency_parts(item, "python")
            if parts:
                results.append(parts)
    return results


def parse_requirements(path: Path) -> list[tuple[str, str]]:
    results = []
    for line in path.read_text(encoding="utf-8").splitlines():
        value = line.split("#", 1)[0].strip()
        if not value or value.startswith(("-", "http:", "https:", "git+", ".", "/")):
            continue
        parts = dependency_parts(value, "python")
        if parts:
            results.append(parts)
    return results


def parse_go_mod(path: Path) -> list[tuple[str, str]]:
    results = []
    in_require = False
    for raw_line in path.read_text(encoding="utf-8").splitlines():
        declaration, _, comment = raw_line.partition("//")
        line = declaration.strip()
        if not line or comment.strip() == "indirect":
            continue
        if line == "require (":
            in_require = True
            continue
        if in_require and line == ")":
            in_require = False
            continue
        if line.startswith("go "):
            results.append(("go", line.split()[1]))
            continue
        fields = line.split()[1:] if line.startswith("require ") else line.split() if in_require else []
        if len(fields) >= 2:
            results.append((fields[0], fields[1]))
    return results


def inspect_target(target: Path) -> tuple[list[dict], list[dict]]:
    """Read supported root manifests and return manifest and dependency records."""
    if not target.is_dir() or target.is_symlink():
        raise ValueError(f"target is not a directory: {target}")
    manifests: list[dict] = []
    dependencies: list[dict] = []

    package_json = target / "package.json"
    if package_json.is_file() and not package_json.is_symlink():
        try:
            data = json.loads(package_json.read_text(encoding="utf-8"))
        except json.JSONDecodeError as exc:
            raise ValueError(f"{package_json.name}: invalid JSON: {exc}") from exc
        if not isinstance(data, dict):
            raise ValueError("package.json must contain a JSON object")
        manifests.append({"path": "package.json", "ecosystem": "js"})
        for section in ("dependencies", "devDependencies", "peerDependencies", "optionalDependencies"):
            values = data.get(section, {})
            if isinstance(values, dict):
                dependencies.extend(
                    {"ecosystem": "js", "name": name, "version": version, "manifest": "package.json"}
                    for name, version in values.items() if isinstance(name, str) and isinstance(version, str)
                )

    pyproject = target / "pyproject.toml"
    if pyproject.is_file() and not pyproject.is_symlink():
        manifests.append({"path": "pyproject.toml", "ecosystem": "python"})
        dependencies.extend(
            {"ecosystem": "python", "name": name, "version": version, "manifest": "pyproject.toml"}
            for name, version in parse_pyproject(pyproject)
        )

    for requirements in sorted(target.glob("requirements*.txt")):
        if not requirements.is_file() or requirements.is_symlink():
            continue
        manifests.append({"path": requirements.name, "ecosystem": "python"})
        dependencies.extend(
            {"ecosystem": "python", "name": name, "version": version, "manifest": requirements.name}
            for name, version in parse_requirements(requirements)
        )

    go_mod = target / "go.mod"
    if go_mod.is_file() and not go_mod.is_symlink():
        manifests.append({"path": "go.mod", "ecosystem": "go"})
        dependencies.extend(
            {"ecosystem": "go", "name": name, "version": version, "manifest": "go.mod"}
            for name, version in parse_go_mod(go_mod)
        )

    dependencies.sort(key=lambda item: (item["ecosystem"], item["name"], item["manifest"]))
    return manifests, dependencies


def skill_packages(skill: dict) -> set[str]:
    match = SKILL_RE.match(skill.get("name", ""))
    if match is None:
        return set()
    package = match.group("package")
    if skill.get("ecosystem") == "python":
        parts = dependency_parts(package, "python")
        if parts is None:
            return set()
        package = parts[0]
    packages = {package}
    if skill.get("ecosystem") == "js" and package in JS_PACKAGE_ALIASES:
        packages.add(JS_PACKAGE_ALIASES[package])
    return packages


def recommend(dependencies: list[dict], skills: list[dict]) -> list[dict]:
    recommendations = []
    for dependency in dependencies:
        version = version_prefix(dependency["version"])
        if version is None:
            continue
        for skill in skills:
            source = version_prefix(skill.get("from_version", ""))
            if not source or len(version) < len(source) or version[:len(source)] != source:
                continue
            packages = skill_packages(skill)
            name = dependency["name"]
            package_matches = name in packages
            if dependency["ecosystem"] == "go" and name != "go":
                package_matches = any(name.endswith("/" + package) or name == package for package in packages)
            if skill.get("ecosystem") == dependency["ecosystem"] and package_matches:
                recommendations.append({
                    "skill_id": skill["id"],
                    "skill_path": skill["path"],
                    "from_version": skill["from_version"],
                    "to_version": skill["to_version"],
                    "dependency": name,
                    "manifest": dependency["manifest"],
                })
    unique = {}
    for item in recommendations:
        unique.setdefault((item["skill_id"], item["dependency"]), item)
    return sorted(unique.values(), key=lambda item: (item["skill_id"], item["dependency"], item["manifest"]))


def render_text(result: dict) -> str:
    lines = ["Detected manifests:"]
    lines.extend(f"- {item['path']} ({item['ecosystem']})" for item in result["manifests"])
    lines.append("Recommendations:")
    if result["recommendations"]:
        for item in result["recommendations"]:
            lines.append(
                f"- {item['skill_id']} ({item['from_version']} -> {item['to_version']}): "
                f"{item['dependency']} in {item['manifest']}"
            )
    else:
        lines.append("- No applicable migration skills found.")
    lines.append(f"Note: {LIMITATION}")
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("target", type=Path, help="Repository directory to inspect (read-only).")
    parser.add_argument("--format", choices=("text", "json"), default="text", help="Output format (default: text).")
    args = parser.parse_args(argv)
    try:
        manifests, dependencies = inspect_target(args.target)
        catalog = build_catalog(ROOT)
    except (OSError, ValueError, json.JSONDecodeError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2

    result = {
        "target": str(args.target),
        "manifests": manifests,
        "recommendations": recommend(dependencies, catalog["skills"]),
        "limitations": [LIMITATION],
    }
    if args.format == "json":
        print(json.dumps(result, indent=2, ensure_ascii=False))
    else:
        print(render_text(result))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
