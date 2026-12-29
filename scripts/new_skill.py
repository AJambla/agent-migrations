#!/usr/bin/env python3
"""Start a migration skill and its before/expected fixtures from the repository template."""

import argparse
from datetime import date
from pathlib import Path
import re

if __package__:
    from .validate_skills import KEBAB_RE, MAX_NAME_LEN, REQUIRED_FILES
else:
    from validate_skills import KEBAB_RE, MAX_NAME_LEN, REQUIRED_FILES

ROOT = Path(__file__).resolve().parent.parent


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--ecosystem", required=True, help="Ecosystem folder, e.g. js")
    parser.add_argument("--name", required=True, help="Kebab-case skill name")
    parser.add_argument("--from", dest="old", required=True, help="Source version, e.g. 5.x")
    parser.add_argument("--to", dest="new", required=True, help="Target version, e.g. 6.x")
    args = parser.parse_args()

    for label, value in (("ecosystem", args.ecosystem), ("name", args.name)):
        if not KEBAB_RE.fullmatch(value) or len(value) > MAX_NAME_LEN:
            parser.error(f"--{label} must be kebab-case and at most {MAX_NAME_LEN} characters")
    for version in (args.old, args.new):
        if not re.fullmatch(r"[a-zA-Z0-9][a-zA-Z0-9._+-]*", version):
            parser.error(f"invalid version: {version!r}")

    template = ROOT / "skills/_template"
    skill = ROOT / "skills" / args.ecosystem / args.name
    fixtures = ROOT / "fixtures" / args.name
    for path in (skill, fixtures):
        if path.exists() or path.is_symlink() or path.resolve() != path:
            parser.error(f"refusing to overwrite or follow a link at {path}")

    # Read all inputs before creating either directory. Ignore local caches in the template.
    files = {}
    versions = f"{args.old} -> {args.new}"
    for relative in ("SKILL.md", *REQUIRED_FILES):
        text = (template / relative).read_text(encoding="utf-8")
        text = text.replace("example-migration", args.name).replace("1.x -> 2.x", versions)
        files[relative] = text

    fields = {
        "ecosystem": args.ecosystem,
        "from_version": f'"{args.old}"',
        "to_version": f'"{args.new}"',
        "last_verified": f'"{date.today().isoformat()}"',
    }
    guide = files["SKILL.md"]
    for key, value in fields.items():
        guide = re.sub(rf"^  {key}:.*$", f"  {key}: {value}", guide, count=1, flags=re.MULTILINE)
    guide = guide.replace("# Example Migration", f"# {args.name}")
    files["SKILL.md"] = re.sub(
        r"^Copy `skills/_template/`.*$",
        "Replace the example rules, references and codemod before using this guide.",
        guide, flags=re.MULTILINE,
    )

    skill.mkdir(parents=True)
    fixtures.mkdir(parents=True)
    for relative, text in files.items():
        target = skill / relative
        target.parent.mkdir(parents=True, exist_ok=True)
        with target.open("x", encoding="utf-8", newline="\n") as output:
            output.write(text)
    for stage in ("before", "expected"):
        (fixtures / stage).mkdir()
    print(f"Created {skill.relative_to(ROOT)} and {fixtures.relative_to(ROOT)}")
    print("Replace the template examples, review risk_level and last_verified, and add fixtures.")


if __name__ == "__main__":
    main()
