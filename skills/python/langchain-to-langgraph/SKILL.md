---
name: langchain-to-langgraph
description: Migrate Python codebases from legacy LangChain chains and AgentExecutor APIs to LangGraph StateGraph (or LangChain v1 create_agent). Use when removing LLMChain, SequentialChain, ConversationChain, initialize_agent, AgentExecutor, or legacy langchain.memory usage.
license: MIT
compatibility: Requires python3 (3.10+). No external codemod runner required.
metadata:
  ecosystem: python
  from_version: "langchain-0.x"
  to_version: "langgraph-0.x-1.x"
  risk_level: high
  last_verified: "2027-01-01"
---

# LangChain Legacy -> LangGraph Migration

Executable playbook for migrating legacy LangChain chains and `AgentExecutor` workflows to explicit LangGraph `StateGraph` orchestration (or the LangGraph-backed `langchain.agents.create_agent`).

> **Safety first:** Create a new Git branch (`git checkout -b chore/migrate-langchain-to-langgraph`) before modifying files.

## Phase 1: Preflight / Detect

Scan the target repository (read-only) and report the blast radius before editing:

```bash
python scripts/detect.py <target-dir>
# Structured JSON for agents/CI:
python scripts/detect.py <target-dir> --json
```

Inspect `pyproject.toml` / `requirements*.txt` for pinned `langchain<1` versions and confirm the Python runtime is `>= 3.10` (LangGraph v1 dropped Python 3.9).

## Phase 2: Codemod (Mechanical Pass)

There is no official single-shot codemod that safely converts arbitrary `AgentExecutor` or `SequentialChain` topologies into `StateGraph` nodes and edges.

Do the mechanical prep first:
1. Remove unused `langchain.chains`, `langchain.agents` (`initialize_agent`, `AgentExecutor`, `AgentType`), and `langchain.memory` imports.
2. If you must defer a legacy import temporarily during an incremental migration, note that LangChain v1 moved legacy APIs to `langchain-classic` (do not mix legacy chains inside new LangGraph nodes).
3. Re-run `python scripts/detect.py <target-dir>` to see the remaining files needing graph refactoring.

## Phase 3: Manual Checklist (Semantic Pass)

Refactor each remaining finding into explicit state, nodes, edges, and checkpointers using:
- [breaking-changes.md](references/breaking-changes.md) — Old API -> LangGraph / v1 mapping table (`LCG-001`–`LCG-009`) and Before/After snippets
- [gotchas.md](references/gotchas.md) — High-frequency runtime traps (`add_messages` reducer, missing `checkpointer`/`thread_id`, unbounded loops, legacy memory objects)

## Phase 4: Verification Gate

Do **not** declare the migration complete until `verify.py` exits `0` (zero `error`-severity findings) and the project's test/typecheck commands pass:

```bash
python scripts/verify.py <target-dir>
# Then run the target repo's own checks (e.g. pytest, mypy, ruff)
```

Review any remaining `warning`-severity findings (`LCG-008`, `LCG-009`) and summarize them clearly for the user.
