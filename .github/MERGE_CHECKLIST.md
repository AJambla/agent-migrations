# Contributor PR Merge Checklist

Use this checklist when merging pull requests into **`develop`**.

## Before Clicking Merge

- [ ] CI (`Validate Skills & Tests`) is green on Python 3.10 and 3.12
- [ ] PR targets `develop` (not `main`)
- [ ] `CHANGELOG.md` has a contributor credit line under `[Unreleased]` (`- Description by @username in #PR`)
- [ ] Any new or modified breaking change / gotcha cites an exact version range and official upstream link
- [ ] Tier 3 fixtures were hand-verified against the official migration guide
- [ ] No new runtime dependencies were added to scanner scripts

## Merge Strategy

Prefer **Squash and merge** for a clean history:

```text
type: short description (closes #N)
```

Preserve contributor credit in the commit body:

```text
Co-authored-by: Contributor Name <email@example.com>
```

## After Merge

- [ ] Delete the merged feature branch
- [ ] Thank the contributor
- [ ] Verify `develop` CI remains green

For cutting a `develop` → `main` release, follow [RELEASE_CHECKLIST.md](RELEASE_CHECKLIST.md).
