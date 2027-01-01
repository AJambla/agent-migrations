"""Tests for read-only dependency and skill matching."""

import io
import json
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path

from scripts import detect_stack

ROOT = Path(__file__).resolve().parent.parent


class DetectStackTests(unittest.TestCase):
    def test_package_json_and_pyproject_recommend_available_skills(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            target = Path(temporary)
            (target / "package.json").write_text(
                json.dumps({"dependencies": {"react": "^18.2.0", "react-dom": "~18.2.0", "unrelated": "https://user:secret@example.org/pkg.tgz"}}),
                encoding="utf-8",
            )
            (target / "pyproject.toml").write_text(
                '[project]\ndependencies = ["pydantic[email]>=1.10,<2.0", "requests>=2"]\n',
                encoding="utf-8",
            )
            (target / "requirements-dev.txt").write_text("pydantic==1.10.12\n", encoding="utf-8")

            manifests, dependencies = detect_stack.inspect_target(target)
            catalog = detect_stack.build_catalog(ROOT)
            recommendations = detect_stack.recommend(dependencies, catalog["skills"])

        self.assertEqual([item["path"] for item in manifests], ["package.json", "pyproject.toml", "requirements-dev.txt"])
        ids = [item["skill_id"] for item in recommendations]
        self.assertEqual(ids, ["js/react-18-to-19", "js/react-18-to-19", "python/pydantic-v1-to-v2"])
        self.assertEqual(recommendations[-1]["manifest"], "pyproject.toml")

    def test_requirements_and_conservative_version_matching(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            path = Path(temporary) / "requirements-dev.txt"
            path.write_text("pydantic==1.10.12\npydantic>=2.0\n-r base.txt\n", encoding="utf-8")
            dependencies = detect_stack.parse_requirements(path)
        self.assertEqual(dependencies, [("pydantic", "==1.10.12"), ("pydantic", ">=2.0")])
        self.assertEqual(detect_stack.version_prefix("==1.10.12"), (1, 10, 12))
        self.assertEqual(detect_stack.version_prefix("~=1.9"), (1, 9))
        self.assertEqual(detect_stack.version_prefix(">=1.10,<2.0"), (1, 10))
        self.assertIsNone(detect_stack.version_prefix(">=1.0"))
        self.assertIsNone(detect_stack.version_prefix("^1 || ^2"))
        self.assertIsNone(detect_stack.version_prefix("workspace:*"))
        self.assertIsNone(detect_stack.version_prefix(">=1,<2.5"))
        self.assertIsNone(detect_stack.version_prefix(">=18 <20"))

    def test_recommendations_ignore_bound_order(self) -> None:
        skills = detect_stack.build_catalog(ROOT)["skills"]
        with tempfile.TemporaryDirectory() as temporary:
            target = Path(temporary)
            for spec in (">=1.10,<2", "<2, >=1.10"):
                with self.subTest(spec=spec):
                    (target / "requirements.txt").write_text(f"pydantic{spec}\n", encoding="utf-8")
                    _, dependencies = detect_stack.inspect_target(target)
                    matches = detect_stack.recommend(dependencies, skills)
                    self.assertEqual([m["skill_id"] for m in matches], ["python/pydantic-v1-to-v2"])
        self.assertIsNone(detect_stack.version_prefix("<3,>=1.10"))
        self.assertIsNone(detect_stack.version_prefix("<=2,>=1.10"))

    def test_go_mod_dependency_matches_a_catalog_skill(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            path = Path(temporary) / "go.mod"
            path.write_text(
                "module example.com/app\n\ngo 1.21.4\nrequire example.com/some-lib v1.4.2\n"
                "require (\n\tgithub.com/other/some-lib v1.4.0 // indirect\n)\n",
                encoding="utf-8",
            )
            dependencies = [
                {"ecosystem": "go", "name": name, "version": version, "manifest": "go.mod"}
                for name, version in detect_stack.parse_go_mod(path)
            ]
        skill = {
            "id": "go/some-lib-v1-to-v2",
            "name": "some-lib-v1-to-v2",
            "ecosystem": "go",
            "from_version": "1.x",
            "to_version": "2.x",
            "path": "skills/go/some-lib-v1-to-v2",
        }
        recommendations = detect_stack.recommend(dependencies, [skill])
        self.assertEqual([item["dependency"] for item in recommendations], ["example.com/some-lib"])
        go_skill = {
            "id": "go/go-1-21-to-1-24",
            "name": "go-1-21-to-1-24",
            "ecosystem": "go",
            "from_version": "1.21.x",
            "to_version": "1.24.x",
            "path": "skills/go/go-1-21-to-1-24",
        }
        runtime_matches = detect_stack.recommend(dependencies, [go_skill])
        self.assertEqual(runtime_matches[0]["skill_id"], go_skill["id"])

    def test_json_and_plain_text_cli_formats(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            target = Path(temporary)
            (target / "package.json").write_text(
                '{"dependencies":{"react":"18.2.0","private-package":"https://user:secret@example.org/pkg.tgz"}}',
                encoding="utf-8",
            )
            stdout = io.StringIO()
            with redirect_stdout(stdout):
                self.assertEqual(detect_stack.main([str(target), "--format", "json"]), 0)
            data = json.loads(stdout.getvalue())
            self.assertEqual(data["recommendations"][0]["skill_id"], "js/react-18-to-19")
            self.assertTrue(data["limitations"])
            self.assertNotIn("secret", stdout.getvalue())
            self.assertNotIn("18.2.0", stdout.getvalue())

            stdout = io.StringIO()
            with redirect_stdout(stdout):
                self.assertEqual(detect_stack.main([str(target)]), 0)
            self.assertIn("js/react-18-to-19", stdout.getvalue())
            self.assertIn("Note:", stdout.getvalue())

    def test_invalid_target_or_manifest_returns_two(self) -> None:
        stderr = io.StringIO()
        with redirect_stderr(stderr):
            self.assertEqual(detect_stack.main(["/missing/agent-migrations-target"]), 2)
        self.assertIn("not a directory", stderr.getvalue())

        with tempfile.TemporaryDirectory() as temporary:
            target = Path(temporary)
            (target / "pyproject.toml").write_text("[project]\ndependencies = 12\n", encoding="utf-8")
            stderr = io.StringIO()
            with redirect_stderr(stderr):
                self.assertEqual(detect_stack.main([str(target)]), 2)
            self.assertIn("dependencies must be an array", stderr.getvalue())
            (target / "pyproject.toml").unlink()
            (target / "package.json").write_text("{invalid", encoding="utf-8")
            stderr = io.StringIO()
            with redirect_stderr(stderr):
                self.assertEqual(detect_stack.main([str(target), "--format", "json"]), 2)
            self.assertIn("package.json", stderr.getvalue())

    def test_python_310_fallback_reads_project_dependency_arrays(self) -> None:
        text = (
            '[project]\n'
            'description = """Example dependencies = [\n"pydantic==1.1"\n]"""\n'
            'dependencies=[\n'
            '# "pydantic==1.9",\n'
            '"requests[foo]",\n'
            '"requests; python_version < \'3.11\'",\n'
            '"pydantic>=1.10,<2"\n]\n'
            '[project.optional-dependencies]\ntest = ["pydantic~=1.9"]\n'
            '[tool.poetry.dependencies]\npydantic = "1.10.1"\n'
        )
        self.assertEqual(
            detect_stack._fallback_pyproject_dependencies(text),
            ["requests[foo]", "requests; python_version < '3.11'", "pydantic>=1.10,<2", "pydantic~=1.9", "pydantic 1.10.1"],
        )

    def test_skill_packages_includes_npm_aliases_only_for_js(self) -> None:
        for package, alias in (("tailwind", "tailwindcss"), ("nextjs", "next")):
            with self.subTest(package=package):
                name = f"{package}-v3-to-v4"
                self.assertEqual(detect_stack.skill_packages({"name": name, "ecosystem": "js"}), {package, alias})
                self.assertEqual(detect_stack.skill_packages({"name": name, "ecosystem": "python"}), {package})

    def test_skill_packages_ignores_unparseable_python_package_name(self) -> None:
        self.assertEqual(
            detect_stack.skill_packages({"name": "_weird-1-to-2", "ecosystem": "python"}),
            set(),
        )


if __name__ == "__main__":
    unittest.main()
