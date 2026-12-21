"""Unit tests for scripts/check_repo.py."""

from __future__ import annotations

from pathlib import Path
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

import check_repo  # noqa: E402


class CheckRepoTests(unittest.TestCase):
    def test_current_repo_passes_workflow_pins_and_readme_sync(self) -> None:
        self.assertEqual(check_repo.check_workflow_pins(ROOT), [])
        self.assertEqual(check_repo.check_readme_skill_sync(ROOT), [])

    def test_unpinned_workflow_action_is_flagged(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            wf_dir = root / ".github" / "workflows"
            wf_dir.mkdir(parents=True)
            (wf_dir / "ci.yml").write_text(
                "jobs:\n  test:\n    steps:\n      - uses: actions/checkout@v4\n",
                encoding="utf-8",
            )
            errors = check_repo.check_workflow_pins(root)
            self.assertEqual(len(errors), 1)
            self.assertIn("not pinned to a 40-character commit SHA", errors[0])

    def test_sha_pinned_workflow_action_passes(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            wf_dir = root / ".github" / "workflows"
            wf_dir.mkdir(parents=True)
            sha = "1" * 40
            (wf_dir / "ci.yml").write_text(
                f"jobs:\n  test:\n    steps:\n      - uses: actions/checkout@{sha} # v4\n",
                encoding="utf-8",
            )
            self.assertEqual(check_repo.check_workflow_pins(root), [])

    def test_readme_sync_detects_missing_and_stale_links(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            skill_dir = root / "skills" / "python" / "demo-v1-to-v2"
            skill_dir.mkdir(parents=True)
            (skill_dir / "SKILL.md").write_text("---\nname: demo-v1-to-v2\n---\n", encoding="utf-8")
            (root / "README.md").write_text(
                "See [old](skills/js/ghost-1-to-2/SKILL.md)\n",
                encoding="utf-8",
            )
            errors = check_repo.check_readme_skill_sync(root)
            self.assertEqual(len(errors), 2)
            self.assertTrue(any("missing link to shipped skill" in e for e in errors))
            self.assertTrue(any("links to missing skill" in e for e in errors))


if __name__ == "__main__":
    unittest.main()
