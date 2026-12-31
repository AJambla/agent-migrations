"""Compare paired migration outputs offline. Only this checkout's scanners run."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
SKILLS = {"pydantic-v1-to-v2": "python", "react-18-to-19": "js"}
ARMS = ("baseline", "assisted")


def verify(fixture: str, output: Path) -> dict:
    before = ROOT / "fixtures" / fixture / "before"
    if output.is_symlink() or not output.is_dir() or any(p.is_symlink() for p in output.rglob("*")):
        raise ValueError(f"{fixture}: expected an output directory without symlinks")
    # An empty migration can look clean to a scanner. The fixture contract
    # preserves the source paths, even when an agent adds new files.
    for source in before.rglob("*"):
        if source.is_file():
            candidate = output / source.relative_to(before)
            if not candidate.is_file() or not candidate.read_bytes().strip():
                raise ValueError(f"{fixture}: missing or empty {source.relative_to(before)}")

    script = ROOT / "skills" / SKILLS[fixture] / fixture / "scripts" / "verify.py"
    result = subprocess.run(
        [sys.executable, "-I", "-B", str(script), str(output), "--json"],
        cwd=ROOT, capture_output=True, text=True, encoding="utf-8", timeout=60,
    )
    if result.returncode not in (0, 1):
        raise ValueError(f"{fixture}: verifier failed with exit {result.returncode}")
    report = json.loads(result.stdout)
    summary = report["summary"]
    findings = report["findings"]
    counts = {key: summary[key] for key in ("errors", "warnings")}
    if (
        report["skill"] != fixture or summary["files_scanned"] < 1
        or not isinstance(findings, list)
        or any(type(n) is not int or n < 0 for n in counts.values())
        or len(findings) != sum(counts.values())
        or counts["errors"] != sum(f["severity"] == "error" for f in findings)
        or counts["warnings"] != sum(f["severity"] == "warning" for f in findings)
        or result.returncode != int(counts["errors"] > 0)
    ):
        raise ValueError(f"{fixture}: inconsistent verifier report")
    return counts


def measure(fixture: str, arm: dict, directory: Path) -> dict:
    if not isinstance(arm, dict) or set(arm) != {"output", "tests", "tokens", "turns"}:
        raise ValueError("each arm needs output, tests, tokens and turns")
    if not isinstance(arm["output"], str) or not arm["output"].strip():
        raise ValueError("output must name a directory")
    if arm["tests"] not in ("passed", "failed", "not_run"):
        raise ValueError("tests must be passed, failed or not_run")
    for key in ("tokens", "turns"):
        n = arm[key]
        if n is not None and (type(n) is not int or n < 0):
            raise ValueError(f"{key} must be a non-negative integer or null")
    counts = verify(fixture, directory / arm["output"])
    return {
        **counts, "tests": arm["tests"], "tokens": arm["tokens"], "turns": arm["turns"],
        "passed": counts["errors"] == 0 and arm["tests"] == "passed",
    }


def summarize(rows: list[dict]) -> dict:
    passed = sum(row["passed"] for row in rows)
    totals = {"trials": len(rows), "passed": passed, "pass_rate": passed / len(rows)}
    for key in ("errors", "warnings", "tokens", "turns"):
        values = [row[key] for row in rows]
        totals[key] = None if None in values else sum(values)
    return totals


def score(path: Path) -> dict:
    manifest = json.loads(path.read_text(encoding="utf-8"))
    metadata = {key: manifest[key] for key in ("agent", "model", "revision")}
    if not all(isinstance(v, str) and v.strip() for v in metadata.values()):
        raise ValueError("agent, model and revision must be non-empty strings")
    if not isinstance(manifest["pairs"], list) or not manifest["pairs"]:
        raise ValueError("expected at least one pair")
    seen = set()
    results = []
    for row in manifest["pairs"]:
        fixture, trial = row["fixture"], row["trial"]
        if fixture not in SKILLS or type(trial) is not int or trial < 1:
            raise ValueError("expected a supported fixture and a positive trial number")
        if (fixture, trial) in seen:
            raise ValueError(f"duplicate pair: {fixture} trial {trial}")
        seen.add((fixture, trial))
        arms = {name: measure(fixture, row[name], path.parent) for name in ARMS}
        results.append({"fixture": fixture, "trial": trial, **arms})
    return {
        "schema_version": 1, **metadata, "pairs": results,
        "summary": {name: summarize([r[name] for r in results]) for name in ARMS},
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("manifest", type=Path, help="paired outputs and usage (see benchmarks/README.md)")
    args = parser.parse_args()
    try:
        report = score(args.manifest.resolve())
    except (OSError, ValueError, KeyError, TypeError, subprocess.TimeoutExpired) as exc:
        parser.error(f"invalid benchmark: {exc}")
    print(json.dumps(report, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
