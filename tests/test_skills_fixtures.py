import importlib.util
import json
from pathlib import Path
from runpy import run_path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parent.parent

SKILLS = [
    ("fastapi-pydantic-v1-to-v2", ROOT / "skills/python/fastapi-pydantic-v1-to-v2", ROOT / "fixtures/fastapi-pydantic-v1-to-v2"),
    ("pydantic-v1-to-v2", ROOT / "skills/python/pydantic-v1-to-v2", ROOT / "fixtures/pydantic-v1-to-v2"),
    ("react-18-to-19", ROOT / "skills/js/react-18-to-19", ROOT / "fixtures/react-18-to-19"),
    ("tailwind-v3-to-v4", ROOT / "skills/js/tailwind-v3-to-v4", ROOT / "fixtures/tailwind-v3-to-v4"),
]


def _run(script: Path, *args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, "-X", "utf8", str(script), *args],
        capture_output=True,
        text=True,
        encoding="utf-8",
    )


class TestSkillFixtures(unittest.TestCase):
    def test_fastapi_pydantic_migration(self) -> None:
        skill = ROOT / "skills/python/fastapi-pydantic-v1-to-v2/scripts"
        fixtures = ROOT / "fixtures/fastapi-pydantic-v1-to-v2"
        result = _run(skill / "detect.py", str(fixtures / "before"), "--json")
        self.assertEqual(result.returncode, 1, result.stderr)
        self.assertEqual(
            [(f["file"], f["line"], f["rule_id"], f["severity"]) for f in json.loads(result.stdout)["findings"]],
            [
                ("app.py", 9, "FAPI-001", "error"),
                ("app.py", 12, "FAPI-004", "error"),
                ("app.py", 19, "FAPI-001", "error"),
                ("app.py", 24, "FAPI-002", "error"),
                ("app.py", 38, "FAPI-003", "warning"),
            ],
        )
        clean = _run(skill / "detect.py", str(fixtures / "expected"), "--json")
        self.assertEqual(clean.returncode, 0, clean.stdout + clean.stderr)
        self.assertEqual(json.loads(clean.stdout)["findings"], [])

    def test_fastapi_aliases_and_route_scope(self) -> None:
        skill = ROOT / "skills/python/fastapi-pydantic-v1-to-v2/scripts"
        with tempfile.TemporaryDirectory() as tmp:
            sample = Path(tmp) / "app.py"
            sample.write_text(
                "from fastapi import APIRouter as Router\n"
                "from pydantic import BaseModel as Model, validator as check\n"
                "router = Router()\n"
                "class Out(Model):\n"
                "    class Config:\n"
                "        orm_mode = True\n"
                "class Child(Out):\n"
                "    pass\n"
                "class Unused(Model):\n"
                "    class Config:\n"
                "        orm_mode = True\n"
                "    @check('name')\n"
                "    def validate(cls, value): return value\n"
                "@router.get('/', response_model=list[Child])\n"
                "async def route(): return []\n"
                "@router.get('/raw', response_model=None)\n"
                "def raw() -> Unused: return None\n"
                "# orm_mode = True\n",
                encoding="utf-8",
            )
            result = _run(skill / "detect.py", tmp, "--json")
            self.assertEqual(result.returncode, 1, result.stderr)
            self.assertEqual(
                [(f["line"], f["rule_id"]) for f in json.loads(result.stdout)["findings"]],
                [(6, "FAPI-002")],
            )

    def test_fastapi_encoder_warning_and_flags(self) -> None:
        skill = ROOT / "skills/python/fastapi-pydantic-v1-to-v2/scripts"
        with tempfile.TemporaryDirectory() as tmp:
            sample = Path(tmp) / "encoders.py"
            sample.write_text(
                "from fastapi.encoders import jsonable_encoder as encode\n"
                "from other import jsonable_encoder\n"
                "encode(item, custom_encoder={})\n"
                "jsonable_encoder(item, custom_encoder={})\n"
                "encode(item, custom_encoder=None)\n",
                encoding="utf-8",
            )
            result = _run(skill / "detect.py", tmp, "--json")
            self.assertEqual(result.returncode, 1, result.stderr)
            self.assertEqual(
                [(f["line"], f["rule_id"]) for f in json.loads(result.stdout)["findings"]],
                [(3, "FAPI-003")],
            )
            self.assertEqual(_run(skill / "verify.py", tmp).returncode, 0)
            self.assertEqual(_run(skill / "detect.py", tmp, "--severity", "error").returncode, 0)
            self.assertEqual(_run(skill / "detect.py", tmp, "--exclude", "encoders.py").returncode, 0)

    def test_tailwind_migration(self) -> None:
        scripts = ROOT / "skills/js/tailwind-v3-to-v4/scripts"
        fixtures = ROOT / "fixtures/tailwind-v3-to-v4"
        result = _run(scripts / "detect.py", str(fixtures / "before"), "--json")
        self.assertEqual(result.returncode, 1, result.stderr)
        findings = json.loads(result.stdout)["findings"]
        self.assertCountEqual(
            [(f["file"], f["line"], f["rule_id"], f["severity"]) for f in findings],
            [
                *(("app.css", n, "TW4-001", "error") for n in (1, 2, 3)),
                ("tailwind.config.js", 3, "TW4-002", "warning"),
                ("app.css", 6, "TW4-003", "error"),
                ("app.css", 6, "TW4-004", "error"),
                ("Button.tsx", 2, "TW4-005", "error"),
                *(("Button.tsx", 2, rule, "warning") for rule in ("TW4-006", "TW4-007", "TW4-008")),
            ],
        )
        clean = _run(scripts / "detect.py", str(fixtures / "expected"))
        self.assertEqual(clean.returncode, 0, clean.stdout + clean.stderr)

    def test_tailwind_valid_v4_utilities_are_advisory(self) -> None:
        scripts = ROOT / "skills/js/tailwind-v3-to-v4/scripts"
        with tempfile.TemporaryDirectory() as tmp:
            (Path(tmp) / "view.jsx").write_text(
                '<div className={\n  "shadow-sm md:hover:ring focus:outline-none"\n} />', encoding="utf-8"
            )
            for cmd, code in (("detect.py", 1), ("verify.py", 0)):
                result = _run(scripts / cmd, tmp, "--json")
                self.assertEqual(result.returncode, code, result.stderr)
                hits = json.loads(result.stdout)["findings"]
                self.assertEqual([h["line"] for h in hits], [2, 2, 2])
                self.assertEqual(_run(scripts / cmd, tmp, "--severity", "error").returncode, 0)

    def test_tailwind_config_bridge_and_exclusions(self) -> None:
        scripts = ROOT / "skills/js/tailwind-v3-to-v4/scripts"
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "app.css").write_text('@import "tailwindcss";\\n@config "./tailwind.config.js";', encoding="utf-8")
            (root / "tailwind.config.js").write_text("module.exports = {plugins: []}", encoding="utf-8")
            (root / "legacy.css").write_text("@tailwind base;", encoding="utf-8")
            result = _run(scripts / "verify.py", tmp, "--json", "--exclude", "legacy.css")
            self.assertEqual(result.returncode, 0, result.stderr)
            findings = json.loads(result.stdout)["findings"]
            self.assertEqual([(f["file"], f["rule_id"]) for f in findings], [("tailwind.config.js", "TW4-002")])

    def test_tailwind_utility_context_and_locations(self) -> None:
        detect = ROOT / "skills/js/tailwind-v3-to-v4/scripts/detect.py"
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp)
            (target / "app.css").write_text(
                '/*\n@tailwind base;\n*/\n.x { content: "@tailwind components;"; flex-grow: 1; }\n'
                '.button { @apply\n  hover:!flex-grow-0; }', encoding="utf-8"
            )
            (target / "view.ts").write_text(
                '// className = "ring"\nconst note = "overflow-ellipsis";\n'
                'const view = { className: "bg-opacity-25x ring-2 shadow-smoke my-outline-none" };\n'
                'node.className = "sm:flex-grow";\n'
                'node.className = `${isFull ? " flex-grow " : ""}`;\n'
                'node.className = `flex-grow-0`;', encoding="utf-8"
            )
            (target / "config.js").write_text(
                'const theme = { extend: {} }; const url = "https://example.org";\n'
                'const props = { class: "ring-opacity-50" };', encoding="utf-8"
            )
            result = _run(detect, tmp, "--json")
            self.assertEqual(result.returncode, 1, result.stderr)
            self.assertEqual(
                [(f["file"], f["line"], f["rule_id"]) for f in json.loads(result.stdout)["findings"]],
                [
                    ("app.css", 6, "TW4-003"), ("config.js", 2, "TW4-005"),
                    ("view.ts", 4, "TW4-003"), ("view.ts", 6, "TW4-003"),
                ],
            )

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

    def test_pydantic_ignores_commented_out_apis(self) -> None:
        scripts = ROOT / "skills/python/pydantic-v1-to-v2/scripts"
        with tempfile.TemporaryDirectory() as tmp:
            for source, status in (
                ("# Previously used model.dict()\ndata = 1\n", 0),
                ("x = 1  # old: model.dict()\n", 0),
                ("x = model.dict()  # still v1\n", 1),
            ):
                with self.subTest(source=source):
                    (Path(tmp) / "client.py").write_text(source, encoding="utf-8")
                    result = _run(scripts / "verify.py", tmp)
                    self.assertEqual(result.returncode, status, result.stdout + result.stderr)

    def test_python_docstrings_preserve_live_code_and_line_numbers(self) -> None:
        scripts = ROOT / "skills/python/pydantic-v1-to-v2/scripts"
        with tempfile.TemporaryDirectory() as tmp:
            source = (
                '"""Old examples:\nuser.dict()\nuser.json()\n"""\n'
                'def encode(user):\n'
                '    """Previously used user.parse_raw()."""; return user.dict()\n'
            )
            (Path(tmp) / "model.py").write_text(source, encoding="utf-8")
            result = _run(scripts / "verify.py", tmp, "--json")
            self.assertEqual(result.returncode, 1, result.stderr)
            findings = json.loads(result.stdout)["findings"]
            self.assertEqual([(f["rule_id"], f["line"]) for f in findings], [("PYD-003", 6)])

    def test_http_json_is_advisory_for_detect_and_verify(self) -> None:
        scripts = ROOT / "skills/python/pydantic-v1-to-v2/scripts"
        with tempfile.TemporaryDirectory() as tmp:
            (Path(tmp) / "client.py").write_text(
                "# Previously used model.dict()\n"
                "data = response.json()\n"
                "result = requests.get(url, params=dict(a=1)).json()\n"
                "reply = httpx.post(url)\n"
                "return_value = reply.json()\n",
                encoding="utf-8",
            )
            for name, status in (("detect.py", 1), ("verify.py", 0)):
                with self.subTest(script=name):
                    result = _run(scripts / name, tmp, "--json")
                    self.assertEqual(result.returncode, status, result.stdout + result.stderr)
                    findings = json.loads(result.stdout)["findings"]
                    self.assertEqual(
                        [(f["rule_id"], f["severity"], f["line"]) for f in findings],
                        [("PYD-004", "warning", line) for line in (2, 3, 5)],
                    )
                    self.assertEqual(_run(scripts / name, tmp, "--severity", "error").returncode, 0)

    def test_http_json_does_not_hide_model_calls(self) -> None:
        verify = ROOT / "skills/python/pydantic-v1-to-v2/scripts/verify.py"
        with tempfile.TemporaryDirectory() as tmp:
            (Path(tmp) / "models.py").write_text(
                "a = response.json(), model.json()\n"
                "response = User.parse_obj(data)\n"
                "b = response.json()\n",
                encoding="utf-8",
            )
            result = _run(verify, tmp, "--json", "--severity", "error")
            self.assertEqual(result.returncode, 1)
            findings = json.loads(result.stdout)["findings"]
            self.assertEqual([f["line"] for f in findings if f["rule_id"] == "PYD-004"], [1, 3])

    def test_http_bindings_do_not_leak_into_model_code(self) -> None:
        verify = ROOT / "skills/python/pydantic-v1-to-v2/scripts/verify.py"
        with tempfile.TemporaryDirectory() as tmp:
            (Path(tmp) / "client.py").write_text(
                "reply = httpx.get(url)\n"
                "def encode(reply: User):\n"
                "    return reply.json()\n"
                "data = reply.json()\n"
                "reply: User = User()\n"
                "serialized = reply.json()\n",
                encoding="utf-8",
            )
            result = _run(verify, tmp, "--json")
            self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
            findings = json.loads(result.stdout)["findings"]
            self.assertEqual(
                [(f["line"], f["severity"]) for f in findings],
                [(3, "error"), (4, "warning"), (6, "error")],
            )

    def test_typed_parameters_take_precedence_over_response_names(self) -> None:
        verify = ROOT / "skills/python/pydantic-v1-to-v2/scripts/verify.py"
        with tempfile.TemporaryDirectory() as tmp:
            (Path(tmp) / "views.py").write_text(
                "def decode(payload: httpx.Response, response: User):\n"
                "    data = payload.json()\n"
                "    return response.json()\n",
                encoding="utf-8",
            )
            result = _run(verify, tmp, "--json")
            self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
            findings = json.loads(result.stdout)["findings"]
            self.assertEqual(
                [(f["line"], f["severity"]) for f in findings],
                [(2, "warning"), (3, "error")],
            )

    def test_nullable_model_fields_without_defaults_are_advisory(self) -> None:
        scripts = ROOT / "skills/python/pydantic-v1-to-v2/scripts"
        with tempfile.TemporaryDirectory() as tmp:
            (Path(tmp) / "model.py").write_text(
                "from typing import Optional\n"
                "import pydantic\n"
                "class User(pydantic.BaseModel):\n"
                "    nickname: Optional[str]\n"
                "    age: int | None\n"
                "    note: None | str\n"
                "    groups: list[str | None]\n"
                "    _private: Optional[int]\n"
                "    name: str\n"
                "    size: int | None = None\n"
                "    rank: Optional[int] = pydantic.Field(default=1)\n"
                "    def update(self, count: int | None):\n"
                "        value: Optional[str]\n"
                "class Plain:\n"
                "    name: Optional[str]\n",
                encoding="utf-8",
            )
            for script, status in (("detect.py", 1), ("verify.py", 0)):
                with self.subTest(script=script):
                    result = _run(scripts / script, tmp, "--json")
                    self.assertEqual(result.returncode, status, result.stdout + result.stderr)
                    findings = json.loads(result.stdout)["findings"]
                    self.assertEqual(
                        [(f["rule_id"], f["severity"], f["line"]) for f in findings],
                        [("PYD-017", "warning", line) for line in (4, 5, 6)],
                    )

    def test_nullable_fields_respect_imported_model_names(self) -> None:
        scripts = ROOT / "skills/python/pydantic-v1-to-v2/scripts"
        with tempfile.TemporaryDirectory() as tmp:
            (Path(tmp) / "model.py").write_text(
                "from pydantic import BaseModel as Model\n"
                "from elsewhere import BaseModel\n"
                "import typing\n"
                "class User(Model):\n"
                "    name: typing.Optional[\n"
                "        str\n"
                "    ]\n"
                "    tags: list[typing.Optional[str]]\n"
                "class Other(BaseModel):\n"
                "    name: str | None\n",
                encoding="utf-8",
            )
            report = _run(scripts / "detect.py", tmp, "--json")
            self.assertEqual(report.returncode, 1, report.stdout + report.stderr)
            self.assertEqual(
                [(f["rule_id"], f["line"]) for f in json.loads(report.stdout)["findings"]],
                [("PYD-017", 5)],
            )

    def test_pydantic_extra_v1_methods(self) -> None:
        scripts = ROOT / "skills/python/pydantic-v1-to-v2/scripts"
        before = ROOT / "fixtures/pydantic-v1-to-v2/before"
        report = _run(scripts / "detect.py", str(before), "--json")
        by_rule = {f["rule_id"]: f["severity"] for f in json.loads(report.stdout)["findings"]}
        for rule_id, severity in (
            ("PYD-011", "error"),
            ("PYD-012", "error"),
            ("PYD-013", "error"),
            ("PYD-014", "warning"),
            ("PYD-015", "warning"),
            ("PYD-016", "warning"),
            ("PYD-017", "warning"),
        ):
            self.assertEqual(by_rule.get(rule_id), severity)

    def test_react_comments_do_not_block_verification(self) -> None:
        scripts = ROOT / "skills/js/react-18-to-19/scripts"
        with tempfile.TemporaryDirectory() as tmp:
            (Path(tmp) / "App.tsx").write_text(
                "// ReactDOM.render(<App />, el);\n"
                "const href = 'https://example.org'; /* ReactDOM.hydrate(app, el);\n"
                "findDOMNode(el);\n"
                "*/ const view = <App />; // useFormState\n"
                'const item = <div>{/* <input ref="old" /> */}</div>;\n',
                encoding="utf-8",
            )
            for name in ("detect.py", "verify.py"):
                result = _run(scripts / name, tmp, "--json")
                self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
                self.assertEqual(json.loads(result.stdout)["findings"], [])

    def test_react_keeps_code_around_comments_and_quoted_delimiters(self) -> None:
        verify = ROOT / "skills/js/react-18-to-19/scripts/verify.py"
        with tempfile.TemporaryDirectory() as tmp:
            source = (
                "const url = 'https://example.org'; ReactDOM.render(app, el); // findDOMNode(el)\n"
                'const marker = "/*"; /* useFormState */ const el = <input ref="old" />;\n'
                "/* old code\n"
                "*/ ReactDOM.hydrate(app, el);\n"
                "import renderer from 'react-test-renderer';\n"
            )
            (Path(tmp) / "App.jsx").write_text(source, encoding="utf-8")
            result = _run(verify, tmp, "--json")
            self.assertEqual(result.returncode, 1)
            findings = json.loads(result.stdout)["findings"]
            self.assertEqual(
                [(f["rule_id"], f["line"]) for f in findings],
                [("R19-001", 1), ("R19-011", 2), ("R19-002", 4), ("R19-010", 5)],
            )
            self.assertEqual(findings[0]["snippet"], source.splitlines()[0])

    def test_react_string_refs(self) -> None:
        scripts = ROOT / "skills/js/react-18-to-19/scripts"
        before = ROOT / "fixtures/react-18-to-19/before"
        report = _run(scripts / "detect.py", str(before), "--json")
        string_refs = [f for f in json.loads(report.stdout)["findings"] if f["rule_id"] == "R19-011"]
        self.assertEqual(len(string_refs), 1)
        self.assertEqual(string_refs[0]["severity"], "error")

        with tempfile.TemporaryDirectory() as tmp:
            for source, status in (
                ('<input ref="myInput" />', 1),
                ("<input ref='myInput' />", 1),
                ("this.refs.myInput.focus();", 1),
                ('// <input ref="commentedOut" />', 0),
                ("<input ref={inputRef} />", 0),
            ):
                with self.subTest(source=source):
                    (Path(tmp) / "Comp.jsx").write_text(source, encoding="utf-8")
                    result = _run(scripts / "verify.py", tmp)
                    self.assertEqual(result.returncode, status, result.stdout + result.stderr)

    def assert_scan_report(self, script: Path, skill_name: str, target: Path) -> None:
        result = _run(script, str(target), "--json")
        self.assertTrue(result.stdout, result.stderr)
        payload = json.loads(result.stdout)
        self.assertEqual(payload["skill"], skill_name)
        self.assertEqual(payload["target"], str(target))
        summary = payload["summary"]
        findings = payload["findings"]
        self.assertIsInstance(findings, list)
        self.assertGreater(summary["files_scanned"], 0)
        self.assertEqual(summary["files_with_findings"], len({f["file"] for f in findings}))
        self.assertEqual(summary["errors"], sum(f["severity"] == "error" for f in findings))
        self.assertEqual(summary["warnings"], sum(f["severity"] == "warning" for f in findings))
        if target.name == "before":
            self.assertGreater(summary["errors"], 0)
            if script.name == "detect.py":
                rules = run_path(str(script))["RULES"]
                required = {rule_id for rule_id, severity, *_ in rules if severity == "error"}
                covered = {f["rule_id"] for f in findings if f["severity"] == "error"}
                missing = sorted(required - covered)
                self.assertEqual(missing, [], f"Missing error rules in {target}: {missing}")
        else:
            self.assertEqual(summary["errors"], 0)
        # Detection also reports advisory findings via its exit code.
        has_findings = bool(findings) if script.name == "detect.py" else summary["errors"] > 0
        self.assertEqual(result.returncode, int(has_findings), result.stdout + result.stderr)

        for finding in findings:
            self.assertNotIn("\\", finding["file"])
            self.assertFalse(Path(finding["file"]).is_absolute())
            self.assertGreaterEqual(finding["line"], 1)
            self.assertRegex(finding["rule_id"], r"^[A-Z][A-Z0-9]*-\d{3}$")
            self.assertIn(finding["severity"], ("error", "warning"))
            for key in ("message", "replacement", "snippet"):
                self.assertIsInstance(finding[key], str)

    def test_detect_and_verify_contracts(self) -> None:
        for skill_name, skill_dir, fixture_dir in SKILLS:
            detect = skill_dir / "scripts/detect.py"
            verify = skill_dir / "scripts/verify.py"
            before = fixture_dir / "before"
            expected = fixture_dir / "expected"

            with self.subTest(skill=skill_name):
                for script in (detect, verify):
                    for target in (before, expected):
                        with self.subTest(script=script.name, fixture=target.name):
                            self.assert_scan_report(script, skill_name, target)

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

    def test_extended_ignore_dirs_are_skipped(self) -> None:
        extra_dirs = (
            ".pytest_cache",
            ".mypy_cache",
            ".ruff_cache",
            ".tox",
            ".turbo",
            "coverage",
            "out",
            ".svelte-kit",
        )
        with tempfile.TemporaryDirectory() as tmp:
            for name in extra_dirs:
                target = Path(tmp) / name
                target.mkdir(parents=True)
                (target / "old.py").write_text("m.dict()\n", encoding="utf-8")
                (target / "old.jsx").write_text("ReactDOM.render(<App />, el);\n", encoding="utf-8")
            for skill_dir in (
                ROOT / "skills/python/pydantic-v1-to-v2",
                ROOT / "skills/js/react-18-to-19",
                ROOT / "skills/_template",
            ):
                with self.subTest(skill=skill_dir.name):
                    res = _run(skill_dir / "scripts/detect.py", tmp, "--json")
                    self.assertEqual(res.returncode, 0, res.stdout + res.stderr)
                    payload = json.loads(res.stdout)
                    self.assertEqual(payload["summary"]["files_scanned"], 0)

    def test_format_flag(self) -> None:
        skill_dirs = (
            ROOT / "skills/_template",
            ROOT / "skills/python/pydantic-v1-to-v2",
            ROOT / "skills/js/react-18-to-19",
        )
        with tempfile.TemporaryDirectory() as tmp:
            (Path(tmp) / "legacy.py").write_text("m.dict()\nDEPRECATED_EXAMPLE_API\n", encoding="utf-8")
            (Path(tmp) / "legacy.jsx").write_text("ReactDOM.render(<App />, el);\n", encoding="utf-8")
            for skill_dir in skill_dirs:
                for script_name in ("detect.py", "verify.py"):
                    script = skill_dir / "scripts" / script_name
                    with self.subTest(script=script):
                        res_json = _run(script, tmp, "--format", "json")
                        self.assertEqual(res_json.returncode, 1, res_json.stdout + res_json.stderr)
                        self.assertIsInstance(json.loads(res_json.stdout), dict)

                        res_text = _run(script, tmp, "--format", "text")
                        self.assertEqual(res_text.returncode, 1, res_text.stdout + res_text.stderr)
                        self.assertIn("Summary:", res_text.stdout)
                        with self.assertRaises(json.JSONDecodeError):
                            json.loads(res_text.stdout)

                        res_legacy = _run(script, tmp, "--json")
                        self.assertEqual(res_legacy.returncode, 1, res_legacy.stdout + res_legacy.stderr)
                        self.assertIsInstance(json.loads(res_legacy.stdout), dict)

                        res_precedence = _run(script, tmp, "--json", "--format", "text")
                        self.assertEqual(res_precedence.returncode, 1, res_precedence.stdout + res_precedence.stderr)
                        self.assertIn("Summary:", res_precedence.stdout)
                        with self.assertRaises(json.JSONDecodeError):
                            json.loads(res_precedence.stdout)

    def test_exclude_flag_skips_matching_dirs_and_globs(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            vendor = root / "vendor"
            vendor.mkdir()
            (vendor / "legacy.py").write_text("m.dict()\n", encoding="utf-8")
            gen = root / "src" / "generated"
            gen.mkdir(parents=True)
            (gen / "schema.py").write_text("m.dict()\n", encoding="utf-8")
            active = root / "src" / "app.py"
            active.write_text("x = 1\n", encoding="utf-8")

            detect = ROOT / "skills/python/pydantic-v1-to-v2/scripts/detect.py"
            verify = ROOT / "skills/python/pydantic-v1-to-v2/scripts/verify.py"

            for script in (detect, verify):
                with self.subTest(script=script.name):
                    res_unfiltered = _run(script, tmp, "--json")
                    self.assertEqual(res_unfiltered.returncode, 1, res_unfiltered.stdout)

                    res_filtered = _run(
                        script,
                        tmp,
                        "--json",
                        "--exclude",
                        "vendor",
                        "--exclude",
                        "src/gen*",
                    )
                    self.assertEqual(res_filtered.returncode, 0, res_filtered.stdout + res_filtered.stderr)
                    payload = json.loads(res_filtered.stdout)
                    self.assertEqual(payload["summary"]["files_scanned"], 1)
                    self.assertEqual(payload["findings"], [])

    def test_verify_imports_are_isolated_in_process(self) -> None:
        orig_path = list(sys.path)
        loaded = {}
        for name, path in (
            ("pydantic-v1-to-v2", ROOT / "skills/python/pydantic-v1-to-v2/scripts/verify.py"),
            ("react-18-to-19", ROOT / "skills/js/react-18-to-19/scripts/verify.py"),
            ("example-migration", ROOT / "skills/_template/scripts/verify.py"),
        ):
            spec = importlib.util.spec_from_file_location(f"verify_{name.replace('-', '_')}", path)
            assert spec is not None and spec.loader is not None
            mod = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(mod)
            loaded[name] = mod.SKILL_NAME
        self.assertEqual(
            loaded,
            {
                "pydantic-v1-to-v2": "pydantic-v1-to-v2",
                "react-18-to-19": "react-18-to-19",
                "example-migration": "example-migration",
            },
        )
        self.assertEqual(sys.path, orig_path)

    def test_case_insensitive_extensions_and_symlinks(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "APP.JSX").write_text("ReactDOM.render(<App />, el);\n", encoding="utf-8")
            (root / "MODEL.PY").write_text("m.dict()\n", encoding="utf-8")
            (root / "SAMPLE.PY").write_text("DEPRECATED_EXAMPLE_API\n", encoding="utf-8")
            for skill_dir in (
                ROOT / "skills/js/react-18-to-19",
                ROOT / "skills/python/pydantic-v1-to-v2",
                ROOT / "skills/_template",
            ):
                with self.subTest(skill=skill_dir.name):
                    res = _run(skill_dir / "scripts/detect.py", tmp, "--json")
                    self.assertEqual(res.returncode, 1, res.stdout + res.stderr)
                    self.assertGreaterEqual(json.loads(res.stdout)["summary"]["errors"], 1)



    def test_severity_filter_and_quiet_mode(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            sample = Path(tmp) / "models.py"
            sample.write_text("names = Model.__fields__\n", encoding="utf-8")
            detect = ROOT / "skills/python/pydantic-v1-to-v2/scripts/detect.py"
            verify = ROOT / "skills/python/pydantic-v1-to-v2/scripts/verify.py"

            # Warning-only file returns 1 with --severity all, 0 with --severity error
            res_all = _run(detect, tmp, "--json", "--severity", "all")
            self.assertEqual(res_all.returncode, 1, res_all.stdout)
            res_err = _run(detect, tmp, "--json", "--severity", "error")
            self.assertEqual(res_err.returncode, 0, res_err.stdout)
            self.assertEqual(json.loads(res_err.stdout)["findings"], [])

            # --quiet suppresses stdout while preserving exit codes
            res_q_detect = _run(detect, tmp, "--quiet")
            self.assertEqual(res_q_detect.returncode, 1)
            self.assertEqual(res_q_detect.stdout, "")

            res_q_verify = _run(verify, tmp, "--quiet", "--severity", "error")
            self.assertEqual(res_q_verify.returncode, 0)
            self.assertEqual(res_q_verify.stdout, "")


if __name__ == "__main__":
    unittest.main()
