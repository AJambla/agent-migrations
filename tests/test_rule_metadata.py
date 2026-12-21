import ast
from pathlib import Path
import re
import unittest

ROOT = Path(__file__).resolve().parent.parent
RULE_ID = re.compile(r"[A-Z][A-Z0-9]*-[0-9]{3}")


def rule_metadata_errors(source: str) -> list[str]:
    """Check the scanners' literal RULES tuples without importing the modules."""
    declarations = []
    for node in ast.parse(source).body:
        if isinstance(node, ast.AnnAssign):
            targets = [node.target]
        elif isinstance(node, ast.Assign):
            targets = node.targets
        else:
            continue
        if any(isinstance(target, ast.Name) and target.id == "RULES" for target in targets):
            declarations.append(node.value)

    if len(declarations) != 1 or not isinstance(declarations[0], (ast.List, ast.Tuple)):
        return ["expected one top-level literal RULES list or tuple"]

    errors: list[str] = []
    seen: set[str] = set()
    for rule in declarations[0].elts:
        location = f"line {rule.lineno}"
        if not isinstance(rule, (ast.List, ast.Tuple)) or len(rule.elts) != 5:
            errors.append(f"{location}: expected a five-field rule")
            continue

        # The third field is a compiled pattern. Only inspect literal metadata.
        rule_id, severity, _, message, replacement = (
            item.value if isinstance(item, ast.Constant) else None for item in rule.elts
        )
        if not isinstance(rule_id, str) or not RULE_ID.fullmatch(rule_id):
            errors.append(f"{location}: invalid rule_id {rule_id!r}")
        elif rule_id in seen:
            errors.append(f"{location}: duplicate rule_id {rule_id}")
        else:
            seen.add(rule_id)

        if severity not in ("error", "warning"):
            errors.append(f"{location}: invalid severity {severity!r}")
        for field, value in (("message", message), ("replacement", replacement)):
            if not isinstance(value, str) or not value.strip():
                errors.append(f"{location}: {field} must be a non-empty string")

    return errors


class TestRuleMetadata(unittest.TestCase):
    def test_all_published_scanners(self) -> None:
        detectors = sorted((ROOT / "skills").glob("*/*/scripts/detect.py"))
        self.assertTrue(detectors, "no published skill detectors found")
        for detector in detectors:
            with self.subTest(skill=detector.parent.parent.name):
                self.assertEqual(rule_metadata_errors(detector.read_text(encoding="utf-8")), [])

    def test_valid_ids_and_severities(self) -> None:
        source = """RULES: list = [
            ("R19-001", "error", re.compile("x"), "Old API", "Use new API"),
            ("R19-002", "warning", re.compile("y"), "Deprecated", "Use replacement"),
        ]"""
        self.assertEqual(rule_metadata_errors(source), [])
        # The same ID is allowed in a separate skill.
        self.assertEqual(rule_metadata_errors(source.replace("RULES: list", "RULES")), [])

    def test_invalid_metadata_and_duplicate_ids(self) -> None:
        source = """RULES = [
            ("PYD-001", "error", re.compile("x"), "Old API", "Use new API"),
            ("PYD-001", "warning", re.compile("x"), "Duplicate", "Use new API"),
            ("pyd-002", "info", re.compile("x"), " ", ""),
            ("PYD-1000", "error", re.compile("x"), 42, None),
        ]"""
        errors = rule_metadata_errors(source)
        self.assertEqual(len(errors), 8, errors)
        for field in ("duplicate rule_id", "invalid rule_id", "invalid severity", "message", "replacement"):
            with self.subTest(field=field):
                self.assertTrue(any(field in error for error in errors), errors)

    def test_unsupported_declarations_fail_clearly(self) -> None:
        for source in (
            'print("no rules")',
            "RULES = make_rules()",
            "RULES = []; RULES = []",
            'RULES = [("PYD-001", "error")]',
        ):
            with self.subTest(source=source):
                self.assertTrue(rule_metadata_errors(source))


if __name__ == "__main__":
    unittest.main()
