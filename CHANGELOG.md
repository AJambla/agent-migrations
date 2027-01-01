# Changelog

All notable changes to `agent-migrations` are documented in this file.

The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and contributor credit uses `- Description by @username in #PR`.

## [Unreleased]

### Fixed
- Match single-major dependency ranges with the upper bound first in `detect_stack.py` by @chienniman in #153

## [0.4.0] - 2027-01-01

### Added
- Add the `python/langchain-to-langgraph` migration skill and fixtures by @AJambla (PR #156, issue #9)
- Add the Tailwind CSS 3.x to 4.x migration skill and fixtures by @WhiteSailLabs (issue #7)
- Reject more unsafe imports and calls that write files in skill scripts by @JoseFernandoMunguiaZertuche (issue #124)
- Warn about nullable Pydantic fields with no default by @ihprokinguni2042-crypto (issue #134)

### Fixed
- Sync the roadmap with shipped v0.3.2 items and keep future sweep automation distinct by @chandanKumar-k (issue #131)
- Bound CI, branch sync, and linked-issue jobs to 10 minutes and serialize branch sync runs by @chandanKumar-k (issue #132)
- Expand external link checks to top-level Markdown files by @SuNeK9 (issue #128)
- Reject catalogs missing required top-level or skill keys in CI by @VENKATESH7569 (issue #126)
- Match Tailwind and Next.js skills to `tailwindcss` and `next` by @Shiva-Chunbuk (issue #123)
- Refresh stale release and sweep notes in README.md and KNOWN_LIMITATIONS.md by @sapeya-dev (issue #130)

## [0.3.2] - 2026-12-31

### Added
- Add read-only skill recommendations from common dependency manifests by @SatyaA27 (issue #104)
- Add advisory warnings for shipped skills with verification dates older than 180 days by @SatyaA27 (issue #105)
- Validate catalog generation and JSON output in the CI gate by @Sinan2114 (issue #108)
- Populate `fixtures/xrepo-manifest.json` with 4 pinned public OSS repos, add manual sweep guide in `fixtures/README.md`, and add offline schema test in `tests/test_xrepo_manifest.py` by @AJambla (PR #120, issue #106)
- Add `docs/agent-prompts.md` with copy-paste agent prompt recipes and link from `README.md` by @AJambla (PR #120, issue #107)
- Add `.github/RELEASE_CHECKLIST.md` matching `.github/workflows/release.yml` and link from `.github/MERGE_CHECKLIST.md` by @AJambla (PR #120, issue #109)

### Fixed
- Validate top-level meta-skills and their local links without requiring migration scripts by @Alper-YLMZ (issue #103)
- Close `HTTPError` responses in `scripts/check_external_links.py` and verify closure in tests by @Song-d-s (issue #102)

## [0.3.1] - 2026-12-29

### Added
- Generate a reproducible skill index with `scripts/build_catalog.py` by @Alper-YLMZ (issue #6)
- Scaffold a migration skill and its fixture directories with `scripts/new_skill.py` by @Alper-YLMZ (issue #48)
- Windows and macOS CI matrix jobs in `.github/workflows/validate.yml` (issue #25, PR #94)
- Release workflow (`.github/workflows/release.yml`) for `develop` to `main` promotions (issue #56)
- `contribute-migration` meta-skill (`skills/contribute-migration/SKILL.md`) for AI-assisted compliant PRs (issue #10)

### Changed
- Ignore React comments and Python docstrings, and report likely HTTP `.json()` calls as warnings by @Alper-YLMZ (issue #3)

## [0.3.0] - 2026-12-23

### Added
- Canonical scanner JSON output schema specification in `docs/scanner-schema.md` (linked from `CONTRIBUTING.md`, `skills/_template/SKILL.md`, `Project-docs/API.md`, and `Project-docs/Database.md`) (issue #83)
- Check that the before fixtures trigger every error rule in the React and Pydantic scanners by @Alper-YLMZ (issue #57)
- Scheduled external link check by @dantebo3010 (#49)

### Changed
- Synced `Project-docs/.planning/ROADMAP.md` and `Project-docs/.planning/STATE.md` with shipped v0.1.x–v0.2.0 checks (issue #82)
- Require a new Git branch reminder in the body of each `SKILL.md` by @Alper-YLMZ (issue #22)

## [0.2.0] - 2026-12-21

### Added
- Governance and trust files: `SECURITY.md`, `CODE_OF_CONDUCT.md`, `CHANGELOG.md`, `KNOWN_LIMITATIONS.md`, `.github/CODEOWNERS`, `.github/MERGE_CHECKLIST.md`, and `.github/dependabot.yml`
- Single-command local/CI runner (`scripts/ci_check.py`) and repository hygiene checker (`scripts/check_repo.py`) covering SHA-pinned workflows and `README.md` skill-table sync
- Out-of-sample real-repo manifest placeholder (`fixtures/xrepo-manifest.json`)
- Automated `develop` ← `main` sync workflow (`.github/workflows/sync-develop-main.yml`)
- Open PR limit workflow (`.github/workflows/limit-open-prs.yml`)
- Unit tests for scanner rule metadata in `tests/test_rule_metadata.py` by @AnkitPorwal04 in #60
- First-time and returning contributor greeting workflow (`.github/workflows/greet-first-time-contributor.yml`)
- Add `--format` flag to `detect.py` and `verify.py` by @qiaobochi040726-source in #59

### Changed
- Pinned all GitHub Actions in `.github/workflows/*.yml` to full commit SHAs
- Updated `.github/workflows/validate.yml` to run `scripts/ci_check.py` with clean-tree verification
- Updated `.github/pull_request_template.md` with contributor credit, changelog line, and risk/false-positive impact fields
- Updated `CONTRIBUTING.md` to require hand-verified fixtures for Tier 3 Gold PRs
- Validate the skill template without requiring its placeholder to match the folder by @devoleve in #12
- Validate risk levels and calendar dates without writing bytecode by @devoleve in #13

## [0.1.0] - 2026-12-21

### Added
- Self-contained, stdlib-only migration skills:
  - `skills/python/pydantic-v1-to-v2`
  - `skills/js/react-18-to-19`
- Skill validator (`scripts/validate_skills.py`) and fixture-backed unit tests (`tests/test_validate_skills.py`, `tests/test_skills_fixtures.py`)
- Reusable skill template (`skills/_template/`)
  
