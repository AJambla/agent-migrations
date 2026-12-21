# Security Policy

`agent-migrations` distributes Markdown instructions and executable Python scripts used by autonomous AI coding agents, so supply-chain integrity and safe execution matter. The threat model, safety rules for bundled scripts, and recommended execution workflow are also documented in [Project-docs/Security.md](Project-docs/Security.md).

## Reporting a Vulnerability

If you discover a security vulnerability in `agent-migrations` (for example, a malicious skill, a prompt injection, or a scanner script that writes files, executes arbitrary code, performs network access, or enables path traversal), please **do not** open a public issue.

Instead, report it privately via GitHub Security Advisories:
https://github.com/AJambla/agent-migrations/security/advisories/new

Please include:
- A clear description of the issue and potential impact
- Affected file(s) and version/commit
- Minimal reproduction steps or proof of concept

## Disclosure Timeline

1. **Report received** — acknowledged within 48 hours
2. **Triage & fix** — developed on a private branch/advisory
3. **Release** — patched on `main` and synced to `develop`
4. **Advisory** — published once the fix is available

## Supported Versions

| Version | Security Support |
| :--- | :--- |
| `v0.1.x` (`main`) | Supported |
| `develop` | Best-effort (active development) |

## Scanner Security Guarantees

All shipped scanner scripts (`skills/<ecosystem>/<skill>/scripts/detect.py` and `verify.py`) are:
- **Python 3.10+ stdlib only** — zero third-party runtime dependencies
- **Strictly read-only and offline** — validated by `scripts/validate_skills.py` to forbid `subprocess`, `urllib`, `http`, `socket`, `eval`, `exec`, and `shutil.rmtree`
- **Self-contained** — zero cross-directory imports
- **Clean-tree verified** — CI asserts `git status --porcelain` is unchanged after running all checks and tests

GitHub Actions in `.github/workflows/` are pinned to full commit SHAs and kept current via `.github/dependabot.yml`.
