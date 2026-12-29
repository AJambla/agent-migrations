import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

from scripts.validate_skills import parse_frontmatter, validate_skill

ROOT = Path(__file__).resolve().parent.parent


class TestNewSkill(unittest.TestCase):
    def setUp(self) -> None:
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        (self.root / "scripts").mkdir()
        for script in ("new_skill.py", "validate_skills.py"):
            shutil.copyfile(ROOT / "scripts" / script, self.root / "scripts" / script)
        shutil.copytree(ROOT / "skills/_template", self.root / "skills/_template")
        self.skill = self.root / "skills/js/vite-v5-to-v6"
        self.fixtures = self.root / "fixtures/vite-v5-to-v6"

    def scaffold(self, ecosystem="js", name="vite-v5-to-v6", old="5.x"):
        return subprocess.run(
            [sys.executable, "-B", "scripts/new_skill.py", "--ecosystem", ecosystem,
             "--name", name, "--from", old, "--to", "6.x"],
            cwd=self.root, capture_output=True, text=True,
        )

    def test_scaffold_matches_metadata_and_scanner_identity(self) -> None:
        result = self.scaffold()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(validate_skill(self.skill), [])
        meta, body = parse_frontmatter((self.skill / "SKILL.md").read_text(encoding="utf-8"))
        self.assertEqual(meta["name"], self.skill.name)
        self.assertEqual(meta["metadata"]["ecosystem"], "js")
        self.assertEqual(meta["metadata"]["from_version"], "5.x")
        self.assertEqual(meta["metadata"]["to_version"], "6.x")
        self.assertIn("5.x -> 6.x", body)
        for stage in ("before", "expected"):
            self.assertTrue((self.fixtures / stage).is_dir())
        for script in ("detect.py", "verify.py"):
            report = subprocess.check_output([
                sys.executable, "-B", str(self.skill / "scripts" / script),
                str(self.fixtures / "before"), "--json",
            ])
            self.assertEqual(json.loads(report)["skill"], self.skill.name)

    def test_existing_destinations_are_preserved(self) -> None:
        self.fixtures.mkdir(parents=True)
        self.assertNotEqual(self.scaffold().returncode, 0)
        self.assertFalse(self.skill.exists())
        self.fixtures.rmdir()
        self.skill.mkdir(parents=True)
        guide = self.skill / "SKILL.md"
        guide.write_text("existing work", encoding="utf-8")
        self.assertNotEqual(self.scaffold().returncode, 0)
        self.assertEqual(guide.read_text(encoding="utf-8"), "existing work")
        self.assertFalse(self.fixtures.exists())

    def test_rejects_bad_inputs_before_writing(self) -> None:
        for args in ({"ecosystem": "../other"}, {"name": "../other"}, {"old": '5.x"\nkey: value'}):
            with self.subTest(args=args):
                self.assertEqual(self.scaffold(**args).returncode, 2)
        self.assertFalse((self.root / "fixtures").exists())
        self.assertEqual(list((self.root / "skills").iterdir()), [self.root / "skills/_template"])
