# Compare migration runs

From the root of a trusted checkout, with Python 3.10+:

```sh
python -B benchmarks/score.py benchmarks/example.json
```

This offline smoke test sends the original fixtures and their reference migrations through the
same scoring path. Expect residual errors on both originals and zero errors on both references.
The React reference still has an advisory warning. Neither arm ran a project test suite, so
both pass rates are zero. These are controls, not evidence of a model improvement.

## Collect paired trials

1. Pin this repository with `git rev-parse HEAD`. For each trial copy one
   [fixture](../fixtures/README.md) twice from its `before/` directory, outside this checkout.
   Keep `expected/` hidden from both runs. For example, on a POSIX shell:

   ```sh
   work=$(mktemp -d)
   cp -R fixtures/pydantic-v1-to-v2/before "$work/baseline"
   cp -R fixtures/pydantic-v1-to-v2/before "$work/assisted"
   ```

2. Use separate fresh contexts and the same agent, model revision, sampling settings,
   tools, network policy, seed if available, time limit and token budget. Alternate which
   arm runs first across trials. Use this prompt in both arms, replacing the bracketed
   text with “Pydantic 1 to 2” or “React 18 to 19”:

   > Migrate this project from [source to target]. Preserve behavior and existing source paths.
   > Keep tests intact. Return the edited project and describe any remaining failures.

   Only the assisted run gets the matching read-only skill directory
   (`skills/python/pydantic-v1-to-v2` or `skills/js/react-18-to-19`) and the instruction
   “Follow this skill's SKILL.md.” Keep the scorer and reference outputs outside both contexts.
3. Freeze each output. Run the same independent, predeclared project tests in isolated
   environments against each. Record the command, dependencies, exit status and log.
   The minimal fixtures have no application test command of their own. Use `not_run`
   unless you can supply a reproducible behavioral test. Never substitute the scanner for it.
4. Copy [example.json](example.json) and enter the actual observations. Include every
   planned trial, even timeouts. Preserve the final workspace on failure. A missing or
   invalid output prevents scoring the comparison, so report the incomplete experiment.
   Run `python -B benchmarks/score.py path/to/manifest.json > report.json`.

## Data contract

Use one agent version, model snapshot and repository commit (`revision`) per file.
Each distinct `(fixture, trial)` has a positive integer trial number and both
`baseline` and `assisted`. Each arm contains:

| Field | Meaning |
| --- | --- |
| `output` | Directory relative to the manifest or absolute. Keep the fixture source files nonempty at their original paths. No symlinks. |
| `tests` | `passed` for a complete passing suite, `failed` for failures or interruption, `not_run` otherwise. |
| `tokens` | Total input plus output tokens charged across all calls, including skill context. |
| `turns` | Model responses, including tool calls and retries. |

Use nonnegative integers for usage and `null` when unavailable. The scorer runs the trusted
checkout's `verify.py --json` on each output. It never runs code or test commands supplied by
a contestant. The test outcomes and usage are contributor-reported. The scorer checks neither
behavioral equivalence nor whether all planned trials were submitted.

Report schema version 1 echoes the experiment metadata and paired observations without paths
or code. Each arm adds `errors` and `warnings` from the [scanner schema](../docs/scanner-schema.md)
and a boolean `passed` requiring zero errors **and** passed tests. Warnings are advisory.
The per-arm `summary` gives trials, passes, pass rate (passes divided by all paired trials),
summed residual findings and summed usage. One unknown value makes that usage total unknown.
Compare rates on the same trial set. A small sample does not establish a general improvement.

Exit 0 means a complete report, even if migrations failed. Exit 2 means invalid evidence
or a verifier failure. Discard any redirected file on error.

## Submit a reproducible result

Follow [the contribution guide](../CONTRIBUTING.md) and target `develop`. Include the manifest
with portable relative paths, sanitized output patches against the pinned fixtures, report,
trial order, exact prompts and settings, test commands, redacted logs and usage source.
Reviewers should be able to reconstruct each output, rerun the tests separately and regenerate
the report. Omit credentials, private source and raw transcripts.
