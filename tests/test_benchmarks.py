"""Exercise the CLI with real scanners and local fixtures, never an agent."""

import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
BENCH = ROOT / "benchmarks"
PYDANTIC = "pydantic-v1-to-v2"
REACT = "react-18-to-19"


def pair(fixture):
    def arm(directory, tokens):
        return {"output": str(ROOT / "fixtures" / fixture / directory),
                "tests": "passed", "tokens": tokens, "turns": 2}

    return {"fixture": fixture, "trial": 1,
            "baseline": arm("before", 120), "assisted": arm("expected", 90)}


class BenchmarkTests(unittest.TestCase):
    def run_score(self, pairs, code=0):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "results.json"
            path.write_text(json.dumps({
                "agent": "test", "model": "stub", "revision": "fixture-only", "pairs": pairs,
            }), encoding="utf-8")
            result = subprocess.run(
                [sys.executable, "-B", str(BENCH / "score.py"), str(path)],
                cwd=tmp, capture_output=True, text=True,
            )
            self.assertEqual(result.returncode, code, result.stderr + result.stdout)
            if code:
                self.assertFalse(result.stdout)
                self.assertIn("error:", result.stderr)
                return None
            return json.loads(result.stdout)

    def test_same_fixtures_with_advisory_warning(self):
        report = self.run_score([pair(PYDANTIC), pair(REACT)])
        self.assertEqual(report["summary"]["baseline"]["pass_rate"], 0)
        self.assertGreater(report["summary"]["baseline"]["errors"], 0)
        assisted = report["summary"]["assisted"]
        self.assertEqual(assisted["pass_rate"], 1)
        self.assertEqual(assisted["warnings"], 1)
        self.assertEqual(assisted["tokens"], 180)
        self.assertEqual(assisted["turns"], 4)
        self.assertEqual(report["pairs"][1]["assisted"]["tests"], "passed")
        self.assertNotIn(str(ROOT), json.dumps(report))

    def test_unreported_usage_and_unrun_tests_do_not_become_zero_or_pass(self):
        for status in ("not_run", "failed"):
            with self.subTest(status=status):
                row = pair(REACT)
                row["assisted"].update(tests=status, tokens=None)
                totals = self.run_score([pair(PYDANTIC), row])["summary"]["assisted"]
                self.assertEqual(totals["pass_rate"], 0.5)
                self.assertIsNone(totals["tokens"])
                self.assertEqual(totals["turns"], 4)

    def test_reject_incomplete_or_duplicate_evidence(self):
        for rows in ([], [pair(REACT), pair(REACT)], [{"fixture": PYDANTIC, "trial": 1}]):
            with self.subTest(rows=rows):
                self.run_score(rows, 2)
        for bad in ({"tokens": True}, {"turns": -1}, {"tests": "green"}, {"output": "missing"}):
            with self.subTest(bad=bad):
                row = pair(REACT)
                row["assisted"].update(bad)
                self.run_score([row], 2)

    def test_cannot_pass_by_removing_the_source_or_switching_fixtures(self):
        with tempfile.TemporaryDirectory() as tmp:
            row = pair(REACT)
            row["baseline"]["output"] = tmp
            self.run_score([row], 2)
            row["baseline"]["output"] = pair(PYDANTIC)["assisted"]["output"]
            self.run_score([row], 2)
            row["fixture"] = "../skills"
            self.run_score([row], 2)

    def test_documented_smoke_is_not_an_agent_result(self):
        result = subprocess.run(
            [sys.executable, "-B", str(BENCH / "score.py"), str(BENCH / "example.json")],
            cwd=ROOT, capture_output=True, text=True, check=True,
        )
        report = json.loads(result.stdout)
        self.assertEqual(report["schema_version"], 1)
        self.assertGreater(report["summary"]["baseline"]["errors"], 0)
        self.assertEqual(report["summary"]["assisted"]["errors"], 0)
        for arm in ("baseline", "assisted"):
            self.assertEqual(report["summary"][arm]["pass_rate"], 0)
            self.assertIsNone(report["summary"][arm]["tokens"])

    def test_distinct_trial_numbers_for_one_fixture(self):
        second = pair(PYDANTIC)
        second["trial"] = 2
        second["assisted"].update(tests="failed", tokens=0, turns=0)
        report = self.run_score([pair(PYDANTIC), second])
        self.assertEqual(report["summary"]["assisted"]["pass_rate"], 0.5)
        self.assertEqual(report["summary"]["assisted"]["tokens"], 90)
