# Security & Safety Model — agent-migrations

Because `agent-migrations` distributes Markdown instructions and executable Python scripts consumed by autonomous AI coding agents, **supply-chain integrity and safe execution** are first-class requirements.

---

## 1. Threat Model

| Threat | Impact | Mitigation |
| :--- | :--- | :--- |
| **Malicious script in a PR** (e.g., network exfiltration, `rm -rf`, credential theft inside `detect.py`/`verify.py`) | Compromises contributor/user machines or CI runners | Strict stdlib-only policy, read-only scanner contract, mandatory human review, no `subprocess`/`urllib`/`socket`/`shutil.rmtree` inside scanners. |
| **Prompt injection inside `SKILL.md` or `gotchas.md`** | Tricks an AI agent into running arbitrary shell commands or exfiltrating `.env` files | PR review guidelines explicitly forbid hidden instructions, encoded payloads, or unrelated shell commands; `SKILL.md` line limit (`<= 200`) keeps files easy to inspect. |
| **Destructive / irreversible migrations** | Corrupts user repo if codemod runs on dirty working tree | Every `SKILL.md` instructs agents to verify a clean git working tree (or create a migration branch) before running any codemod. |
| **Hallucinated / poisoned upgrade advice** | Causes broken production builds or security regressions | Provenance rule: every breaking change & gotcha must cite exact version ranges and an official upstream changelog/doc link. |
| **Path traversal / symlink loops in scanners** | Excessive disk scanning or reading outside target dir | Scanners resolve target strictly, skip ignored dirs, and only read allowed source extensions. |
| **Large / binary file DoS** | Crashes or hangs `detect.py`/`verify.py` | Only scan known text source extensions; handle decode errors safely (`errors="ignore"`). |

## 2. Script Safety Rules (Enforced by Review & Future CI Checks)

1. **Read-Only Guarantee:** `detect.py` and `verify.py` must **never** modify, create, or delete files in the target repository.
2. **Zero Network Access:** Bundled scripts must **never** make HTTP requests, download remote code, or spawn `curl | bash`.
3. **Zero External Dependencies:** Bundled scripts use Python 3 stdlib only, eliminating transitive npm/PyPI supply-chain attacks inside the skill pack itself.
4. **No Secret Scanning/Logging:** Findings may include only the matched source line snippet for migration context—never dump full files or `.env` files.

## 3. Recommended Safe Execution for Users & Agents

- Always run migrations on a **new Git branch** (`git checkout -b chore/migrate-<pkg>-v<to>`).
- Inspect `scripts/detect.py` and `scripts/verify.py` before running third-party skills in sensitive environments.
- Never let an agent bypass `verify.py` failures or delete tests just to turn a check green.

## 4. Reporting Security Issues

If you discover a malicious skill, prompt injection, or unsafe command in this repository, please open a **private GitHub Security Advisory** (do not post exploit payloads in public issues) once the GitHub repository is published.

## 5. Future Security Enhancements (v0.2 – v0.3)
- Automated **static AST security check** in `scripts/validate_skills.py` flagging forbidden imports (`urllib`, `http`, `socket`, `subprocess`, `eval`, `exec`) inside `scripts/detect.py` and `scripts/verify.py`.
- GitHub Actions **least-privilege permissions** (`permissions: contents: read`) and pinned action versions.
