import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parent.parent

SKILLS = [
    ("pydantic-v1-to-v2", ROOT / "skills/python/pydantic-v1-to-v2", ROOT / "fixtures/pydantic-v1-to-v2"),
    ("react-18-to-19", ROOT / "skills/js/react-18-to-19", ROOT / "fixtures/react-18-to-19"),
]


def _run(script: Path, *args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, str(script), *args],
        capture_output=True,
        text=True,
        encoding="utf-8",
    )


class TestSkillFixtures(unittest.TestCase):
    def test_settings_imports(self) -> None:
        scripts = ROOT / "skills/python/pydantic-v1-to-v2/scripts"
        before = ROOT / "fixtures/pydantic-v1-to-v2/before"
        report = _run(scripts / "detect.py", str(before), "--json")
        settings = [f for f in json.loads(report.stdout)["findings"] if f["rule_id"] == "PYD-007"]
        self.assertEqual([(f["line"], f["severity"]) for f in settings], [(1, "error")])

        with tempfile.TemporaryDirectory() as tmp:
            for source, status in (
                ("from pydantic import BaseSettings", 1),
                ("from pydantic import BaseSettings as BS", 1),
                ("from pydantic import (\n    BaseSettings as BS,\n)", 1),
                ("from pydantic import BaseSettings\nif", 1),
                ("from pydantic import BaseModel as BaseSettings", 0),
                ("from pydantic_settings import BaseSettings", 0),
            ):
                with self.subTest(source=source):
                    (Path(tmp) / "model.py").write_text(source, encoding="utf-8")
                    result = _run(scripts / "verify.py", tmp)
                    self.assertEqual(result.returncode, status, result.stdout + result.stderr)

    def test_detect_and_verify_contracts(self) -> None:
        for skill_name, skill_dir, fixture_dir in SKILLS:
            detect = skill_dir / "scripts/detect.py"
            verify = skill_dir / "scripts/verify.py"
            before = fixture_dir / "before"
            expected = fixture_dir / "expected"

            with self.subTest(skill=skill_name):
                res_detect = _run(detect, str(before), "--json")
                self.assertEqual(res_detect.returncode, 1, res_detect.stdout + res_detect.stderr)
                payload = json.loads(res_detect.stdout)
                self.assertEqual(payload["skill"], skill_name)
                self.assertGreater(payload["summary"]["errors"], 0)
                self.assertTrue(payload["findings"])
                first = payload["findings"][0]
                for key in ("file", "line", "rule_id", "severity", "message", "replacement", "snippet"):
                    self.assertIn(key, first)

                res_verify_before = _run(verify, str(before))
                self.assertEqual(res_verify_before.returncode, 1, res_verify_before.stdout)

                res_verify_expected = _run(verify, str(expected))
                self.assertEqual(res_verify_expected.returncode, 0, res_verify_expected.stdout)

                missing = fixture_dir / "does-not-exist"
                self.assertEqual(_run(detect, str(missing)).returncode, 2)
                self.assertEqual(_run(verify, str(missing)).returncode, 2)

    def test_warning_only_does_not_fail_verify(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            sample = Path(tmp) / "models.py"
            sample.write_text("# comment about __fields__\n", encoding="utf-8")
            verify = ROOT / "skills/python/pydantic-v1-to-v2/scripts/verify.py"
            res = _run(verify, tmp)
            self.assertEqual(res.returncode, 0, res.stdout)
            self.assertIn("warning(s)", res.stdout)

    def test_ignored_directories_are_skipped(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            ignored = Path(tmp) / "node_modules" / "pkg"
            ignored.mkdir(parents=True)
            (ignored / "legacy.jsx").write_text("ReactDOM.render(<App />, el);\n", encoding="utf-8")
            detect = ROOT / "skills/js/react-18-to-19/scripts/detect.py"
            res = _run(detect, tmp, "--json")
            self.assertEqual(res.returncode, 0, res.stdout)
            payload = json.loads(res.stdout)
            self.assertEqual(payload["summary"]["files_scanned"], 0)


if __name__ == "__main__":
    unittest.main()
