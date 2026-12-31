"""Schema checks for fixtures/xrepo-manifest.json (offline, no network)."""

from __future__ import annotations

import json
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MANIFEST_PATH = ROOT / "fixtures" / "xrepo-manifest.json"
SHA_RE = re.compile(r"^[0-9a-f]{40}$")


class XrepoManifestTest(unittest.TestCase):
    def test_manifest_schema_and_pinned_refs(self) -> None:
        data = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
        self.assertEqual(data.get("schema_version"), 1)

        repos = data.get("repos")
        self.assertIsInstance(repos, list)
        self.assertGreaterEqual(len(repos), 3)

        seen_names: set[str] = set()
        for entry in repos:
            with self.subTest(entry=entry.get("name")):
                name = entry.get("name", "")
                self.assertTrue(name)
                self.assertNotIn(name, seen_names)
                seen_names.add(name)

                url = entry.get("url", "")
                self.assertTrue(url.startswith("https://github.com/"))

                ref = entry.get("ref", "")
                self.assertRegex(ref, SHA_RE)

                skill = entry.get("skill", "")
                self.assertTrue((ROOT / "skills" / skill / "SKILL.md").is_file())


if __name__ == "__main__":
    unittest.main()
