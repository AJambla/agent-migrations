---
name: fastapi-pydantic-v1-to-v2
description: Migrate FastAPI applications from Pydantic 1.x to 2.x, checking route models, ORM responses, validation and JSON encoding behavior. Complements general Pydantic migration guidance.
license: MIT
compatibility: Python 3.10+ stdlib for scanning. FastAPI >=0.128.0 requires Pydantic 2.x. Optional bump-pydantic for model rewrites.
metadata:
  ecosystem: python
  from_version: "1.x"
  to_version: "2.x"
  risk_level: medium
  last_verified: "2027-01-01"
---

# FastAPI with Pydantic v1 to v2

Create a new Git branch (`git switch -c chore/migrate-fastapi-pydantic-v2`) before
modifying the application. Establish passing endpoint tests on the old versions
and inspect the installed FastAPI and Pydantic versions and dependency pins.

## Phase 1: Detect

Run the read-only offline scanner:

```sh
python scripts/detect.py /path/to/app --json
```

Summarize the affected files, errors and warnings. The AST scanner focuses on
same-module Pydantic models connected to decorated FastAPI/APIRouter path
operations (including local inheritance and nested annotated fields), plus
custom encoders passed to an imported FastAPI `jsonable_encoder`.
It recognizes direct imports and common aliases, not dynamic router registration,
models imported from other files, or dynamically assembled types. Review skipped
syntax errors, cross-module models, dependency injection and custom routes
manually; use the separate general Pydantic skill for other v1 APIs.

## Phase 2: Official codemod

Follow the [FastAPI migration guide](https://fastapi.tiangolo.com/how-to/migrate-from-pydantic-v1-to-pydantic-v2/)
and Pydantic's official codemod on the application branch:

```sh
uvx bump-pydantic /path/to/app
```

This optional tool can download packages and edits files. Review its diff and
update the dependency pins/lockfile for the target FastAPI and Pydantic versions.
Re-run the detector. FastAPI 0.100.0 introduced v2 support; the temporary
`pydantic.v1` bridge in FastAPI 0.119.0–0.127.x is gone as of 0.128.0.
Do not rely on that bridge as the completed migration.

## Phase 3: Semantic checklist

Read [breaking changes](references/breaking-changes.md) and
[gotchas](references/gotchas.md) for findings.

- Convert the full request and response model graph to v2, including nested models.
- Preserve the response schema and filtering; use `from_attributes=True` for ORM
  responses that previously depended on `orm_mode=True`.
- Keep FastAPI's response validation in place. If returning a direct JSONResponse,
  intentionally serialize the content first; do not bypass a response model to
  hide a migration error.
- Move model-field encoding to v2 serializers when needed; do not globally
  remove valid custom encoders for non-model values.
- Verify valid and invalid requests, validation status codes and error payloads,
  ORM responses, aliases, null/default behavior and OpenAPI.

## Phase 4: Verify

```sh
python scripts/verify.py /path/to/app --json
```

Detection exits 1 for any finding; verification exits 1 for errors and 0 for
warnings only or no findings. Both exit 2 for an invalid target. Review every
warning and run the application's API tests, typecheck and other checks.
A passing static scan is not a substitute for runtime endpoint tests or dependency
compatibility verification.
