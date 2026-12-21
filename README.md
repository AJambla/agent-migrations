# agent-migrations

Executable, fixture-verified **migration & upgrade playbook skills** for AI coding agents and developers.

Coding agents often hallucinate deprecated APIs or leave codebases half-migrated during major upgrades. Every skill in this repo follows the open [`agentskills.io`](https://agentskills.io) `SKILL.md` standard and enforces a strict **4-phase contract**:

1. **Preflight (Detect)** — Run `scripts/detect.py` to list every affected file and deprecated API before editing.
2. **Codemod (Mechanical Pass)** — Run the official ecosystem codemod instead of wasting tokens on repetitive rewrites.
3. **Manual Checklist (Semantic Pass)** — Walk through `references/breaking-changes.md` and `references/gotchas.md` for behavioral edge cases.
4. **Verification Gate** — Run `scripts/verify.py` (must exit `0` with zero `error`-severity findings) plus the project's tests/build.

## Quickstart

Install a skill directly into Claude Code, Cursor, Codex, Copilot, Windsurf, or Gemini CLI via [`npx skills`](https://skills.sh):

```bash
# List available skills
npx skills add AJambla/agent-migrations --list

# Install a specific migration skill
npx skills add AJambla/agent-migrations --skill pydantic-v1-to-v2
npx skills add AJambla/agent-migrations --skill react-18-to-19
```

## Available Skills (v0.1 MVP)

| Skill | Ecosystem | Upgrade Path | Risk | Fixtures |
| :--- | :--- | :--- | :--- | :--- |
| [`pydantic-v1-to-v2`](skills/python/pydantic-v1-to-v2/SKILL.md) | `python` | `1.x` → `2.x` | `medium` | Verified |
| [`react-18-to-19`](skills/js/react-18-to-19/SKILL.md) | `js` | `18.x` → `19.x` | `medium` | Verified |

## Validate Locally

Zero external dependencies — Python 3.10+ stdlib only:

```bash
python scripts/validate_skills.py
python -m unittest discover -s tests -v
```

## Contributing

Both **developers** and **AI coding agents** are welcome! See [CONTRIBUTING.md](CONTRIBUTING.md) and [AGENTS.md](AGENTS.md).

## Roadmap

Planned next: `js/tailwind-v3-to-v4`, `js/nextjs-14-to-16`, `python/langchain-to-langgraph`, `contribute-migration` meta-skill, AST-aware rules, and benchmark harness. See [Project-docs/.planning/ROADMAP.md](Project-docs/.planning/ROADMAP.md).

## License

[MIT](LICENSE)
