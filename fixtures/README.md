# Fixtures & Out-of-Sample Sweep (`xrepo-manifest.json`)

This folder contains:

- `pydantic-v1-to-v2/` and `react-18-to-19/`: minimal `before/` and `expected/` fixtures verified automatically in CI.
- `xrepo-manifest.json`: pinned public OSS repositories for **manual**, offline false-positive sweeps. No network calls run inside `scripts/ci_check.py`.

## Running a Manual Sweep

1. Clone a repo from `xrepo-manifest.json` into a temporary directory outside this repository and check out the pinned `ref`:
   ```bash
   git clone --filter=blob:none <url> /tmp/xrepo-target
   git -C /tmp/xrepo-target checkout <ref>
   ```
2. Run the matching skill scanners (read-only):
   ```bash
   python skills/<skill>/scripts/detect.py /tmp/xrepo-target --json
   python skills/<skill>/scripts/verify.py /tmp/xrepo-target
   ```
3. Review any `error` or noisy `warning` findings. If you find a confirmed false positive, record it in `KNOWN_LIMITATIONS.md` (with repo name, pinned SHA, file path, and `rule_id`) before refining the scanner rule.
