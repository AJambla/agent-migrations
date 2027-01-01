import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from scripts.build_catalog import count_rules

ROOT = Path(__file__).resolve().parent.parent


class TestBuildCatalog(unittest.TestCase):
    def test_cli_builds_the_same_catalog_on_stdout_and_disk(self) -> None:
        cmd = [sys.executable, "-B", str(ROOT / "scripts/build_catalog.py")]
        with tempfile.TemporaryDirectory() as tmp:
            stdout = subprocess.check_output(cmd, cwd=tmp)
            subprocess.run([*cmd, "--output", "catalog.json"], cwd=tmp, check=True)
            self.assertEqual(stdout, (Path(tmp) / "catalog.json").read_bytes())

        catalog = json.loads(stdout)
        self.assertEqual(catalog["schema_version"], "1.0")
        skills = catalog["skills"]
        ids = [skill["id"] for skill in skills]
        self.assertEqual(ids, sorted(set(ids)))
        self.assertFalse(any("_template" in key for key in ids))
        latest = max(skill["last_verified"] for skill in skills)
        self.assertEqual(catalog["generated_at"], latest + "T00:00:00Z")
        by_id = {skill["id"]: skill for skill in skills}
        for key, old, new, count in (
            ("js/react-18-to-19", "18.x", "19.x", 11),
            ("js/tailwind-v3-to-v4", "3.x", "4.x", 8),
            ("python/pydantic-v1-to-v2", "1.x", "2.x", 17),
            ("python/fastapi-pydantic-v1-to-v2", "1.x", "2.x", 4),
        ):
            with self.subTest(skill=key):
                entry = by_id[key]
                self.assertEqual(entry["path"], f"skills/{key}")
                self.assertEqual([entry["ecosystem"], entry["name"]], key.split("/"))
                self.assertEqual((entry["from_version"], entry["to_version"]), (old, new))
                self.assertEqual(entry["risk_level"], "medium")
                self.assertTrue(entry["has_fixtures"])
                self.assertEqual(entry["rule_count"], count)

    def test_counts_literal_rules_without_running_the_detector(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            detector = Path(tmp) / "detect.py"
            detector.write_text("RULES = (first(), second())\nraise RuntimeError\n", encoding="utf-8")
            self.assertEqual(count_rules(detector), 2)
            detector.write_text("RULES = make_rules()\n", encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "RULES"):
                count_rules(detector)
