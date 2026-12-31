# Gotchas — Pydantic v1 -> v2

## 1. `@field_validator` requires `@classmethod` and drops `values` parameter
- **Versions:** `pydantic 1.x -> 2.x`
- **Symptom:** `TypeError` or missing `values` dict inside validator after renaming `@validator` to `@field_validator`.
- **Cause:** v2 passes `info: ValidationInfo` instead of `values`, and field validators must be `@classmethod`.
- **Verified Fix:**
  ```python
  # Before (v1)
  @validator("confirm_password")
  def passwords_match(cls, v, values):
      if v != values.get("password"):
          raise ValueError("mismatch")
      return v

  # After (v2)
  @field_validator("confirm_password")
  @classmethod
  def passwords_match(cls, v: str, info: ValidationInfo) -> str:
      if v != info.data.get("password"):
          raise ValueError("mismatch")
      return v
  ```
- **Reference:** https://docs.pydantic.dev/latest/migration/#changes-to-validators

## 2. `BaseSettings` requires installing `pydantic-settings`
- **Versions:** `pydantic 1.x -> 2.x`
- **Symptom:** `PydanticImportError: BaseSettings has been moved to the pydantic-settings package`.
- **Cause:** Settings management was extracted to a standalone package in v2.
- **Verified Fix:** Add `pydantic-settings>=2.0` to `pyproject.toml`/`requirements.txt` and import `from pydantic_settings import BaseSettings`.
- **Reference:** https://docs.pydantic.dev/latest/migration/#basesettings-has-moved-to-pydantic-settings

## 3. `model_dump(mode="json")` vs `model_dump()`
- **Versions:** `pydantic 1.x -> 2.x`
- **Symptom:** `TypeError: Object of type datetime/UUID is not JSON serializable` when passing `model.model_dump()` to `json.dumps()`.
- **Cause:** `model_dump()` returns Python objects by default.
- **Verified Fix:** Use `model.model_dump(mode="json")` or `model.model_dump_json()`.
- **Reference:** https://docs.pydantic.dev/latest/migration/#changes-to-pydanticbasemodel

## 4. A nullable field can still be required (`PYD-017`)
- **Versions:** `pydantic 1.x -> 2.x`
- **Symptom:** An input that omits `nickname` now raises a missing-field validation error, even though `nickname=None` works.
- **Cause:** In v2, `Optional[str]` and `str | None` permit a null value. Without a default, the caller must still supply the field.
- **Verified Fix:** To keep accepting omitted values, write `nickname: Optional[str] = None` or `nickname: str | None = None`. Leave the annotation alone when callers must explicitly provide a value or `None`. The scanner reports a warning so either choice can be reviewed.
- **Reference:** https://docs.pydantic.dev/latest/migration/#required-optional-and-nullable-fields
