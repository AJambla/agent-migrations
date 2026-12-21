from pathlib import Path
import tempfile
import unittest

from scripts.validate_skills import parse_frontmatter, validate_repo, validate_skill


VALID_SKILL_MD = """---
name: sample-migration
description: Migrate sample-pkg from 1.x to 2.x. Use when upgrading sample-pkg.
license: MIT
compatibility: Requires python3 (3.10+).
metadata:
  ecosystem: python
  from_version: "1.x"
  to_version: "2.x"
  risk_level: medium
  last_verified: "2026-12-21"
---

# Sample Migration

## Phase 1: Preflight / Detect
Run `scripts/detect.py`.

## Phase 2: Codemod
Run official codemod.

## Phase 3: Manual Checklist
See [breaking-changes.md](references/breaking-changes.md) and [gotchas.md](references/gotchas.md).

## Phase 4: Verification Gate
Run `scripts/verify.py`.
"""


def _write_valid_skill(root: Path, name: str = "sample-migration", skill_md: str = VALID_SKILL_MD) -> Path:
    skill_dir = root / name
    (skill_dir / "scripts").mkdir(parents=True, exist_ok=True)
    (skill_dir / "references").mkdir(parents=True, exist_ok=True)
    (skill_dir / "SKILL.md").write_text(skill_md, encoding="utf-8")
    (skill_dir / "scripts" / "detect.py").write_text("print('ok')\n", encoding="utf-8")
    (skill_dir / "scripts" / "verify.py").write_text("print('ok')\n", encoding="utf-8")
    (skill_dir / "references" / "breaking-changes.md").write_text("# Breaking Changes\n", encoding="utf-8")
    (skill_dir / "references" / "gotchas.md").write_text("# Gotchas\n", encoding="utf-8")
    return skill_dir


class TestValidateSkills(unittest.TestCase):
    def test_parse_frontmatter_handles_quotes_colons_and_metadata(self) -> None:
        text = (
            "---\n"
            "name: demo-skill\n"
            'description: "Use when upgrading: v1 -> v2"\n'
            "metadata:\n"
            '  from_version: "1.0"\n'
            "  url: https://example.com/guide\n"
            "\n"
            "---\n"
            "# Body\n"
        )
        meta, body = parse_frontmatter(text)
        self.assertEqual(meta["name"], "demo-skill")
        self.assertEqual(meta["description"], "Use when upgrading: v1 -> v2")
        self.assertEqual(meta["metadata"]["from_version"], "1.0")
        self.assertEqual(meta["metadata"]["url"], "https://example.com/guide")
        self.assertEqual(body.strip(), "# Body")

    def test_valid_skill_passes(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            skill_dir = _write_valid_skill(Path(tmp))
            self.assertEqual(validate_skill(skill_dir), [])

    def test_missing_frontmatter_fails(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            skill_dir = _write_valid_skill(Path(tmp), skill_md="# No frontmatter\n")
            errors = validate_skill(skill_dir)
            self.assertTrue(any("frontmatter" in e.lower() for e in errors), errors)

    def test_name_mismatch_and_non_kebab_fail(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            bad_md = VALID_SKILL_MD.replace("name: sample-migration", "name: Bad_Name")
            skill_dir = _write_valid_skill(Path(tmp), name="sample-migration", skill_md=bad_md)
            errors = validate_skill(skill_dir)
            self.assertTrue(any("kebab-case" in e.lower() for e in errors), errors)
            self.assertTrue(any("match" in e.lower() for e in errors), errors)

    def test_oversized_skill_md_fails(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            big_md = VALID_SKILL_MD + ("\nline" * 210)
            skill_dir = _write_valid_skill(Path(tmp), skill_md=big_md)
            errors = validate_skill(skill_dir)
            self.assertTrue(any("200" in e for e in errors), errors)

    def test_broken_relative_link_fails(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            bad_md = VALID_SKILL_MD.replace("references/gotchas.md", "references/missing.md")
            skill_dir = _write_valid_skill(Path(tmp), skill_md=bad_md)
            errors = validate_skill(skill_dir)
            self.assertTrue(any("missing.md" in e for e in errors), errors)

    def test_python_syntax_error_and_missing_file_fail(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            skill_dir = _write_valid_skill(Path(tmp))
            (skill_dir / "scripts" / "detect.py").write_text("def broken(:\n", encoding="utf-8")
            (skill_dir / "references" / "gotchas.md").unlink()
            errors = validate_skill(skill_dir)
            self.assertTrue(any("syntax" in e.lower() for e in errors), errors)
            self.assertTrue(any("gotchas.md" in e for e in errors), errors)

    def test_template_only_relaxes_folder_name(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            template = _write_valid_skill(root, "_template")
            self.assertEqual(validate_repo(root, include_template=True), [])
            (template / "references/gotchas.md").unlink()
            (template / "scripts/detect.py").write_text("if :", encoding="utf-8")
            errors = validate_repo(root, include_template=True)
            for message in ("missing required file", "broken relative link", "Python syntax error"):
                self.assertTrue(any(message in e for e in errors), errors)
            self.assertEqual(validate_repo(root), [])

    def test_validate_repo_skips_template_by_default(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            _write_valid_skill(root / "python", name="sample-migration")
            bad_template = root / "_template"
            bad_template.mkdir()
            (bad_template / "SKILL.md").write_text("# incomplete\n", encoding="utf-8")

            self.assertEqual(validate_repo(root, include_template=False), [])
            errors = validate_repo(root, include_template=True)
            self.assertTrue(len(errors) > 0)


if __name__ == "__main__":
    unittest.main()
