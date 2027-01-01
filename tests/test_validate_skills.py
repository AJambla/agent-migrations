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

Work on a new Git branch before modifying files.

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
    def test_fenced_comments_do_not_count_as_phase_headings(self) -> None:
        for fence in ("```", "~~~"):
            with self.subTest(fence=fence), tempfile.TemporaryDirectory() as tmp:
                body = VALID_SKILL_MD.replace(
                    "## Phase 2: Codemod", f"{fence}sh\n# Run the codemod\n{fence}"
                )
                skill = _write_valid_skill(Path(tmp), skill_md=body)
                self.assertEqual(
                    validate_skill(skill),
                    [f"{skill}: missing required section heading for phase 'codemod'"],
                )

    def test_metadata_values_and_read_only_syntax_check(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            skill = _write_valid_skill(Path(tmp))
            for risk in ("low", "medium", "high"):
                (skill / "SKILL.md").write_text(VALID_SKILL_MD.replace("medium", risk), encoding="utf-8")
                self.assertEqual(validate_skill(skill), [])
            self.assertFalse((skill / "scripts/__pycache__").exists())
            for key, old, bad in (("risk_level", "medium", "unknown"),
                                  ("last_verified", "2026-12-21", "2026-02-30"),
                                  ("last_verified", "2026-12-21", "20261221")):
                with self.subTest(value=bad):
                    (skill / "SKILL.md").write_text(VALID_SKILL_MD.replace(old, bad), encoding="utf-8")
                    self.assertTrue(any(key in e for e in validate_skill(skill)))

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

    def test_branch_warning_in_skill_body(self) -> None:
        warning = "Work on a new Git branch before modifying files."
        with tempfile.TemporaryDirectory() as tmp:
            skill = _write_valid_skill(Path(tmp))
            for instruction in (
                "Start on a NEW BRANCH.",
                "Run `git checkout -b migrate`.",
                "Run `git switch --create migrate`.",
                "```sh\ngit switch -c migrate\n```",
            ):
                with self.subTest(instruction=instruction):
                    text = VALID_SKILL_MD.replace(warning, instruction)
                    (skill / "SKILL.md").write_text(text, encoding="utf-8")
                    self.assertEqual(validate_skill(skill), [])

            for instruction in ("", "Run `git switch main`.", "Run `git checkout -bypass`."):
                with self.subTest(instruction=instruction):
                    text = VALID_SKILL_MD.replace(warning, instruction)
                    text = text.replace("Use when upgrading", "Use a new Git branch when upgrading")
                    (skill / "SKILL.md").write_text(text, encoding="utf-8")
                    self.assertTrue(any("new Git branch" in error for error in validate_skill(skill)))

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

    def test_link_checker_ignores_code_strips_titles_and_blocks_traversal(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "outside.md").write_text("# Outside\n", encoding="utf-8")
            md = (
                VALID_SKILL_MD
                + "\nSee [gotchas](references/gotchas.md \"Title\") and `[fake](missing.md)`.\n"
                + "```md\n[code](also-missing.md)\n```\n"
            )
            skill_dir = _write_valid_skill(root, skill_md=md)
            self.assertEqual(validate_skill(skill_dir), [])

            escape_md = VALID_SKILL_MD + "\nSee [leak](../outside.md).\n"
            (skill_dir / "SKILL.md").write_text(escape_md, encoding="utf-8")
            errors = validate_skill(skill_dir)
            self.assertTrue(any("escapes skill directory" in e for e in errors), errors)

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

    def test_cross_directory_imports_rejected(self) -> None:
        cases = (
            ("from .. import shared\n", "relative import"),
            ("from ..other_skill.scripts import detect\n", "relative import"),
            ("from scripts.validate_skills import validate_skill\n", "cross-directory import"),
            ("import skills.python.other\n", "cross-directory import"),
        )
        for source, expected in cases:
            with self.subTest(source=source.strip()), tempfile.TemporaryDirectory() as tmp:
                skill_dir = _write_valid_skill(Path(tmp))
                (skill_dir / "scripts" / "detect.py").write_text(source, encoding="utf-8")
                errors = validate_skill(skill_dir)
                self.assertTrue(any(expected in e and "detect.py:1" in e for e in errors), errors)

    def test_forbidden_imports_and_calls_rejected(self) -> None:
        cases = (
            ("import subprocess\n", "forbidden import 'subprocess'"),
            ("import urllib.request\n", "forbidden import 'urllib.request'"),
            ("from shutil import rmtree\n", "forbidden import from 'shutil'"),
            ("eval('1+1')\n", "forbidden call 'eval()'"),
            ("exec('pass')\n", "forbidden call 'exec()'"),
            ("__import__('os')\n", "forbidden call '__import__()'"),
            ("import os.path\n", "forbidden import 'os.path'"),
            ("import ctypes\n", "forbidden import 'ctypes'"),
            ("import importlib\n", "forbidden import 'importlib'"),
            ("from importlib import import_module\n", "forbidden import from 'importlib'"),
            ("import ftplib\n", "forbidden import 'ftplib'"),
            ("from smtplib import SMTP\n", "forbidden import from 'smtplib'"),
            ("import webbrowser\n", "forbidden import 'webbrowser'"),
            ("import importlib.util; importlib.import_module('os')\n", "forbidden call '.import_module()'"),
            ("open('a.txt', 'w')\n", "forbidden open() with write mode 'w'"),
            ("open('a.txt', mode='ab')\n", "forbidden open() with write mode 'ab'"),
            ("open('a.txt', 'r+')\n", "forbidden open() with write mode 'r+'"),
            ("import io; io.open('a.txt', 'x')\n", "forbidden open() with write mode 'x'"),
            ("path.open('w', encoding='utf-8')\n", "forbidden open() with write mode 'w'"),
            ("path.write_text('x')\n", "forbidden call '.write_text()'"),
            ("path.write_bytes(b'x')\n", "forbidden call '.write_bytes()'"),
            ("path.unlink()\n", "forbidden call '.unlink()'"),
            ("path.rename('b.txt')\n", "forbidden call '.rename()'"),
            ("path.mkdir()\n", "forbidden call '.mkdir()'"),
        )
        for source, expected in cases:
            with self.subTest(source=source.strip()), tempfile.TemporaryDirectory() as tmp:
                skill_dir = _write_valid_skill(Path(tmp))
                (skill_dir / "scripts" / "detect.py").write_text(source, encoding="utf-8")
                errors = validate_skill(skill_dir)
                self.assertTrue(any(expected in e and "detect.py:1" in e for e in errors), errors)

    def test_reads_and_printing_accepted(self) -> None:
        source = (
            "import importlib.util\n"
            "import sys\n"
            "from pathlib import Path\n"
            "path = Path('a.txt')\n"
            "open('w')\n"
            "open('a.txt', 'rb')\n"
            "path.open()\n"
            "path.open('r', encoding='utf-8')\n"
            "path.read_text(encoding='utf-8').replace('a', 'b')\n"
            "sys.stdout.write('ok')\n"
        )
        with tempfile.TemporaryDirectory() as tmp:
            skill_dir = _write_valid_skill(Path(tmp))
            (skill_dir / "scripts" / "detect.py").write_text(source, encoding="utf-8")
            self.assertEqual(validate_skill(skill_dir), [])

    def test_compatibility_length_and_type(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            long_compat = "x" * 501
            bad_md = VALID_SKILL_MD.replace("Requires python3 (3.10+).", long_compat)
            skill_dir = _write_valid_skill(Path(tmp), skill_md=bad_md)
            errors = validate_skill(skill_dir)
            self.assertTrue(any("compatibility" in e and "500" in e for e in errors), errors)

    def test_duplicate_frontmatter_keys_rejected(self) -> None:
        top_dup = "---\nname: a\nname: b\n---\n# Body\n"
        with self.assertRaisesRegex(ValueError, "Duplicate frontmatter key"):
            parse_frontmatter(top_dup)
        meta_dup = "---\nname: a\nmetadata:\n  ecosystem: python\n  ecosystem: js\n---\n# Body\n"
        with self.assertRaisesRegex(ValueError, "Duplicate frontmatter key in 'metadata'"):
            parse_frontmatter(meta_dup)

    def test_invalid_utf8_skill_md_returns_error(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            skill_dir = _write_valid_skill(Path(tmp))
            (skill_dir / "SKILL.md").write_bytes(b"\xff\xfeinvalid utf8")
            errors = validate_skill(skill_dir)
            self.assertTrue(any("UTF-8" in e for e in errors), errors)

    def test_meta_skill_can_link_to_its_own_files_without_migration_scaffolding(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            _write_valid_skill(root / "python")
            skill = root / "write-guide"
            (skill / "references").mkdir(parents=True)
            (skill / "references" / "guide.md").write_text("# Guide", encoding="utf-8")
            text = "---\nname: write-guide\ndescription: Write a guide\n---\n[Guide](references/guide.md#guide)\n"
            padding = "\n" * (200 - len(text.splitlines()))
            (skill / "SKILL.md").write_text(text + padding, encoding="utf-8")
            self.assertEqual(validate_repo(root), [])

    def test_invalid_meta_skill_is_reported_by_repo_validation(self) -> None:
        header = b"---\nname: write-guide\ndescription: Write a guide\n---\n"
        cases = [
            (b"\xff", "UTF-8"),
            (b"---\nname: write-guide\n", "invalid frontmatter"),
            (header.replace(b"write-guide", b"other"), "does not match folder name"),
            (header.replace(b"Write a guide", b"'  '"), "'description'"),
            (header + b"\n" * (201 - len(header.splitlines())), "201 lines"),
            (header + b"[Missing](missing.md)", "broken relative link"),
            (header + b"[Outside](../outside.md)", "escapes skill directory"),
        ]
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            skill = root / "write-guide"
            skill.mkdir()
            for content, expected in cases:
                with self.subTest(expected=expected):
                    (skill / "SKILL.md").write_bytes(content)
                    errors = validate_repo(root)
                    self.assertTrue(any(expected in error for error in errors), errors)

    def test_contribute_migration_meta_skill(self) -> None:
        meta_skill = Path(__file__).resolve().parent.parent / "skills" / "contribute-migration" / "SKILL.md"
        text = meta_skill.read_text(encoding="utf-8")
        self.assertLessEqual(len(text.splitlines()), 200)
        meta, body = parse_frontmatter(text)
        self.assertEqual(meta.get("name"), "contribute-migration")
        self.assertTrue(isinstance(meta.get("description"), str) and meta["description"].strip())
        self.assertIn("new Git branch", body)
        self.assertIn("Provenance rule", body)
        self.assertIn("Zero hallucination", body)


if __name__ == "__main__":
    unittest.main()
