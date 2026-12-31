"""Unit tests for scripts/check_repo.py."""

from __future__ import annotations

from contextlib import redirect_stderr, redirect_stdout
from datetime import date
import io
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

import check_repo  # noqa: E402


class CheckRepoTests(unittest.TestCase):
    def test_current_repo_passes_workflow_pins_and_readme_sync(self) -> None:
        self.assertEqual(check_repo.check_workflow_pins(ROOT), [])
        self.assertEqual(check_repo.check_readme_skill_sync(ROOT), [])

    def test_skill_freshness_warns_only_after_180_days(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            for skill in ("python/demo", "js/other", "_template", "contribute-migration"):
                path = root / "skills" / skill / "SKILL.md"
                path.parent.mkdir(parents=True)
                path.write_text('---\nmetadata:\n  last_verified: "2024-01-01"\n---\n', encoding="utf-8")

            self.assertEqual(check_repo.check_skill_freshness(root, date(2024, 6, 29)), [])
            warnings = check_repo.check_skill_freshness(root, date(2024, 6, 30))
            self.assertEqual(len(warnings), 2)
            self.assertIn("skills/js/other/SKILL.md", warnings[0])
            self.assertIn("skills/python/demo/SKILL.md", warnings[1])
            self.assertIn("2024-01-01", warnings[0])
            self.assertIn("181 days", warnings[0])

    def test_skill_freshness_warning_does_not_fail_repo_checks(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            skill = root / "skills/python/demo/SKILL.md"
            skill.parent.mkdir(parents=True)
            skill.write_text("---\nmetadata:\n  last_verified: 2024-01-01\n---\n", encoding="utf-8")
            (root / "README.md").write_text("[demo](skills/python/demo/SKILL.md)", encoding="utf-8")
            stderr = io.StringIO()
            with patch.object(check_repo, "date", wraps=date) as clock:
                clock.today.return_value = date(2024, 6, 30)
                with redirect_stderr(stderr), redirect_stdout(io.StringIO()):
                    self.assertEqual(check_repo.main(["--root", tmp]), 0)
            self.assertIn("WARNING: skills/python/demo/SKILL.md", stderr.getvalue())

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
