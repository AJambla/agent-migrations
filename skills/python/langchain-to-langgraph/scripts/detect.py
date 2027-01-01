#!/usr/bin/env python3
"""Read-only detector for legacy LangChain chain and agent APIs migrating to LangGraph."""

from __future__ import annotations

import argparse
import ast
import fnmatch
import io
import json
from pathlib import Path
import re
import sys
import tokenize

SKILL_NAME = "langchain-to-langgraph"
IGNORE_DIRS = {
    ".git",
    "node_modules",
    ".venv",
    "venv",
    "__pycache__",
    "dist",
    "build",
    ".next",
    ".pytest_cache",
    ".mypy_cache",
    ".ruff_cache",
    ".tox",
    ".turbo",
    "coverage",
    "out",
    ".svelte-kit",
}
EXTENSIONS = {".py"}
LEGACY_AGENT_IMPORTS = {"initialize_agent", "AgentExecutor", "AgentType"}

# Each rule: (rule_id, severity, regex, message, replacement)
RULES: list[tuple[str, str, re.Pattern[str], str, str]] = [
    (
        "LCG-001",
        "error",
        re.compile(r"^\s*from\s+langchain\.chains\b(?:\.\w+)*\s+import\b"),
        "Deprecated langchain.chains import detected.",
        "Replace legacy chains with LangGraph StateGraph nodes or LCEL (prompt | llm) inside nodes.",
    ),
    (
        "LCG-002",
        "error",
        re.compile(r"\bLLMChain\s*\("),
        "Legacy LLMChain usage detected.",
        "Replace LLMChain with prompt | llm (LCEL) directly or inside a StateGraph node.",
    ),
    (
        "LCG-003",
        "error",
        re.compile(r"\b(?:Simple)?SequentialChain\s*\("),
        "Legacy SequentialChain usage detected.",
        "Replace sequential chains with StateGraph nodes connected by add_edge(...).",
    ),
    (
        "LCG-004",
        "error",
        re.compile(r"\bConversationChain\s*\("),
        "Legacy ConversationChain usage detected.",
        "Replace ConversationChain with StateGraph, an add_messages reducer, and a checkpointer.",
    ),
    (
        "LCG-005",
        "error",
        re.compile(r"^\s*from\s+langchain\.agents\s+import\b.*\b(?:initialize_agent|AgentExecutor|AgentType)\b"),
        "Deprecated langchain.agents legacy API import detected.",
        "Replace with langchain.agents.create_agent (LangGraph-backed) or a custom StateGraph loop.",
    ),
    (
        "LCG-006",
        "error",
        re.compile(r"\binitialize_agent\s*\("),
        "Legacy initialize_agent() call detected.",
        "Replace with langchain.agents.create_agent or a custom StateGraph with conditional edges.",
    ),
    (
        "LCG-007",
        "error",
        re.compile(r"\bAgentExecutor\s*\("),
        "Legacy AgentExecutor usage detected.",
        "Replace AgentExecutor with a compiled LangGraph StateGraph or create_agent.",
    ),
    (
        "LCG-008",
        "warning",
        re.compile(r"\bAgentType\."),
        "Legacy AgentType enum reference detected.",
        "Replace implicit agent type selection with explicit StateGraph conditional edges or create_agent.",
    ),
    (
        "LCG-009",
        "warning",
        re.compile(r"(?:\bConversationBufferMemory\s*\(|^\s*from\s+langchain\.memory\s+import\b)"),
        "Legacy LangChain memory API detected.",
        "Replace legacy memory objects with StateGraph state (add_messages) and a checkpointer.",
    ),
]


def _legacy_import_lines(text: str) -> tuple[set[int], set[int]] | None:
    """Return AST-verified line numbers for (LCG-001, LCG-005), or None on syntax errors."""
    if "langchain" not in text:
        return set(), set()
    try:
        tree = ast.parse(text)
    except (SyntaxError, RecursionError):
        return None
    chain_lines: set[int] = set()
    agent_lines: set[int] = set()
    for node in ast.walk(tree):
        if not isinstance(node, ast.ImportFrom) or node.level != 0 or not node.module:
            continue
        if node.module == "langchain.chains" or node.module.startswith("langchain.chains."):
            chain_lines.add(node.lineno)
        elif node.module == "langchain.agents" and any(
            alias.name in LEGACY_AGENT_IMPORTS for alias in node.names
        ):
            agent_lines.add(node.lineno)
    return chain_lines, agent_lines


def code_lines(text: str, raw_lines: list[str]) -> list[str]:
    """Mask comments and string literals (including multiline docstrings).

    Falls back to raw lines if the source cannot be tokenized.
    """
    lines = list(raw_lines)
    try:
        for tok in tokenize.generate_tokens(io.StringIO(text).readline):
            if tok.type not in (tokenize.COMMENT, tokenize.STRING):
                continue
            # Before Python 3.12, f-string tokens include live expressions.
            if tok.type == tokenize.STRING and re.match("(?i)r?f", tok.string):
                continue
            start, left = tok.start
            end, right = tok.end
            for row in range(start, end + 1):
                line = lines[row - 1]
                a = left if row == start else 0
                b = right if row == end else len(line)
                lines[row - 1] = line[:a] + " " * (b - a) + line[b:]
    except (tokenize.TokenError, SyntaxError):
        return list(raw_lines)
    return lines


def _is_excluded(rel_path: Path, excludes: list[str]) -> bool:
    if not excludes:
        return False
    rel_posix = rel_path.as_posix()
    for raw in excludes:
        pattern = raw.replace("\\", "/").strip("/")
        if not pattern:
            continue
        if any(fnmatch.fnmatch(part, pattern) for part in rel_path.parts):
            return True
        if fnmatch.fnmatch(rel_posix, pattern) or fnmatch.fnmatch(rel_posix, f"{pattern}/*"):
            return True
        if rel_posix.startswith(f"{pattern}/"):
            return True
    return False


def scan_target(target: Path, excludes: list[str] | None = None) -> tuple[int, list[dict[str, object]]]:
    files_scanned = 0
    findings: list[dict[str, object]] = []
    exclude_patterns = excludes or []
    target_root = target.resolve()
    for path in sorted(target.rglob("*")):
        rel_path = path.relative_to(target)
        if any(part in IGNORE_DIRS for part in rel_path.parts):
            continue
        if _is_excluded(rel_path, exclude_patterns):
            continue
        if path.is_symlink():
            continue
        if not path.is_file() or path.suffix.lower() not in EXTENSIONS:
            continue
        try:
            path.resolve().relative_to(target_root)
            text = path.read_text(encoding="utf-8", errors="ignore")
        except (OSError, ValueError) as exc:
            print(f"Warning: skipping unreadable file {rel_path.as_posix()}: {exc}", file=sys.stderr)
            continue
        files_scanned += 1
        rel = rel_path.as_posix()
        raw_lines = text.splitlines()
        masked_lines = code_lines(text, raw_lines)
        ast_imports = _legacy_import_lines(text)
        for line_no, (raw_line, line) in enumerate(zip(raw_lines, masked_lines), start=1):
            for rule_id, severity, pattern, message, replacement in RULES:
                if ast_imports is not None and rule_id == "LCG-001":
                    matched = line_no in ast_imports[0]
                elif ast_imports is not None and rule_id == "LCG-005":
                    matched = line_no in ast_imports[1]
                else:
                    matched = bool(pattern.search(line))
                if matched:
                    findings.append(
                        {
                            "file": rel,
                            "line": line_no,
                            "rule_id": rule_id,
                            "severity": severity,
                            "message": message,
                            "replacement": replacement,
                            "snippet": raw_line.strip()[:160],
                        }
                    )
    return files_scanned, findings


def emit_report(target: Path, files_scanned: int, findings: list[dict[str, object]], as_json: bool) -> None:
    errors = sum(1 for f in findings if f["severity"] == "error")
    warnings = sum(1 for f in findings if f["severity"] == "warning")
    files_with = len({f["file"] for f in findings})
    if as_json:
        payload = {
            "skill": SKILL_NAME,
            "target": str(target),
            "summary": {
                "files_scanned": files_scanned,
                "files_with_findings": files_with,
                "errors": errors,
                "warnings": warnings,
            },
            "findings": findings,
        }
        print(json.dumps(payload, indent=2))
        return

    for f in findings:
        level = "ERROR" if f["severity"] == "error" else "WARN "
        print(f"[{f['rule_id']}] {level} {f['file']}:{f['line']} — {f['message']}")
    print(f"Summary: {errors} error(s), {warnings} warning(s) across {files_with} file(s).")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=f"Detect deprecated patterns for {SKILL_NAME}.")
    parser.add_argument("target", nargs="?", default=".", help="Target directory to scan")
    parser.add_argument("--format", choices=("text", "json"), default=None, help="Output format (default: text)")
    parser.add_argument("--json", action="store_true", help="Alias for --format json")
    parser.add_argument(
        "--exclude",
        action="append",
        default=[],
        metavar="PATTERN",
        help="Exclude a directory name or glob pattern (repeatable)",
    )
    parser.add_argument(
        "--severity",
        choices=("all", "error"),
        default="all",
        help="Filter reported findings by severity (default: all)",
    )
    parser.add_argument(
        "--quiet",
        action="store_true",
        help="Suppress report output and rely on exit codes",
    )
    args = parser.parse_args(argv)

    target = Path(args.target)
    if not target.is_dir():
        print(f"Error: target directory not found: {target}", file=sys.stderr)
        return 2

    files_scanned, findings = scan_target(target, excludes=args.exclude)
    if args.severity == "error":
        findings = [f for f in findings if f["severity"] == "error"]
    if not args.quiet:
        emit_report(target, files_scanned, findings, args.json if args.format is None else args.format == "json")
    return 1 if findings else 0


if __name__ == "__main__":
    raise SystemExit(main())
