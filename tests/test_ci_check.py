import io
import json
import unittest
from contextlib import redirect_stderr
from unittest.mock import patch

from scripts import ci_check


class TestCatalogCheck(unittest.TestCase):
    def check_output(self, catalog, expected_code, message=""):
        errors = io.StringIO()
        with patch.object(ci_check.subprocess, "run") as run, redirect_stderr(errors):
            run.return_value.returncode = 0
            run.return_value.stdout = json.dumps(catalog).encode()
            self.assertEqual(ci_check._check_catalog(), expected_code)
        self.assertIn(message, errors.getvalue())

    def test_required_catalog_keys(self):
        catalog = {"schema_version": "1.0", "generated_at": "2026-01-01", "skills": []}
        self.check_output(catalog, 0)
        for key in catalog:
            with self.subTest(key=key):
                incomplete = catalog.copy()
                del incomplete[key]
                self.check_output(incomplete, 1, key)

    def test_required_keys_on_every_skill(self):
        skill = {"id": "demo/example", "rule_count": 0, "path": "skills/demo/example"}
        catalog = {"schema_version": "1.0", "generated_at": "2026-01-01", "skills": [skill]}
        self.check_output(catalog, 0)
        for key in skill:
            with self.subTest(key=key):
                incomplete = skill.copy()
                del incomplete[key]
                self.check_output(dict(catalog, skills=[skill, incomplete]), 1, f"skills[1].{key}")

    def test_wrong_container_types(self):
        catalog = {"schema_version": "1.0", "generated_at": "2026-01-01"}
        self.check_output([], 1, "object")
        self.check_output(dict(catalog, skills={}), 1, "array")
        self.check_output(dict(catalog, skills=[None]), 1, "skills[0]")
