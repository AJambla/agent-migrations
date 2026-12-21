> **Important:** Open all pull requests against **`develop`** (not `main`).
> `main` is the default branch for major releases only and receives updates from `develop`.

## Summary

- **Contribution Tier:** Tier 1 (Gotcha-only) / Tier 2 (New Skill) / Tier 3 (Fixture-backed Gold)
- **Skill(s) touched:**
- **Official upstream migration reference:**

## Risk / False-Positive Impact

Does this PR change scanner rules (`detect.py` / `verify.py`), severities, or fixture expectations?

- [ ] No
- [ ] Yes — tested on fixtures and false-positive impact noted below:

## Contributor Credit

- GitHub username: `@`
- [ ] Added a short entry to `CHANGELOG.md` under `[Unreleased]` (or not needed)

## Checklist

- [ ] Targets the **`develop`** branch (not `main`)
- [ ] `python -B scripts/ci_check.py --clean-tree` passes
- [ ] Every breaking change / gotcha includes version range + official upstream link
- [ ] Scripts (`detect.py` / `verify.py`) are stdlib-only, read-only, offline, and self-contained
- [ ] Tier 3 fixtures (`expected/`) are hand-verified against the official migration guide, not blindly copied from scanner output
- [ ] `SKILL.md` is <= 200 lines and warns users/agents to work on a new Git branch
