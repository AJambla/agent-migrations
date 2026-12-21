> **Important:** Open all pull requests against **`develop`** (not `main`).
> `main` is the default branch for major releases only and receives updates from `develop`.

## Summary

- **Contribution Tier:** Tier 1 (Gotcha-only) / Tier 2 (New Skill) / Tier 3 (Fixture-backed Gold)
- **Skill(s) touched:**
- **Official upstream migration reference:**

## Checklist

- [ ] Targets the **`develop`** branch (not `main`)
- [ ] `python scripts/validate_skills.py` passes
- [ ] `python -m unittest discover -s tests -v` passes
- [ ] Every breaking change / gotcha includes version range + official upstream link
- [ ] Scripts (`detect.py` / `verify.py`) are stdlib-only, read-only, offline, and self-contained
- [ ] `SKILL.md` is <= 200 lines and warns users/agents to work on a new Git branch
