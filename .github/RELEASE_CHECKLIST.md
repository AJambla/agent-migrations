# Release Checklist (`develop` → `main`)

Use this checklist when cutting a versioned release. Pushing a `v*` tag triggers [`.github/workflows/release.yml`](workflows/release.yml), which creates the GitHub Release automatically.

## SemVer Rules

Matches `Project-docs/.planning/ROADMAP.md`:

- **Patch (`vX.Y.Z`):** Bug fixes, gotcha additions, CI/doc wrap-ups.
- **Minor (`vX.Y.0`):** New migration skills or backward-compatible features.
- **Major (`v1.0.0` / `v2.0.0`):** Stable contract release (`v1.0.0`) or breaking contract changes (`v2.0.0`).

## Steps

1. **Update `CHANGELOG.md`** on `develop`:
   - Move items from `[Unreleased]` into a dated `[X.Y.Z] - YYYY-MM-DD` section.
   - Keep an empty `[Unreleased]` section at the top.
2. **Run the full CI gate locally:**
   ```bash
   python -B scripts/ci_check.py --clean-tree
   ```
   Confirm exit code `0` with no errors or `ResourceWarning`.
3. **Open and merge the release PR** (`develop` → `main`):
   - Wait for `Validate Skills & Tests` to pass.
   - Merge into `main`.
4. **Create and push the annotated tag from `main`:**
   ```bash
   git checkout main
   git pull origin main
   git tag -a vX.Y.Z -m "vX.Y.Z"
   git push origin vX.Y.Z
   ```
5. **Confirm the GitHub Release:**
   - Open Actions and confirm `.github/workflows/release.yml` succeeded.
   - Verify the `vX.Y.Z` release and generated notes appear on the GitHub Releases page.
   - If a tag was pushed earlier without a release, trigger `release.yml` manually via `workflow_dispatch` with `tag: vX.Y.Z`.
