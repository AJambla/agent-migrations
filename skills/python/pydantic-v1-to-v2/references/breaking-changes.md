# Breaking Changes — Pydantic v1 -> v2

Official guide: https://docs.pydantic.dev/latest/migration/

| Rule ID | Old API (v1) | New API (v2) | Auto / Manual | Severity |
| :--- | :--- | :--- | :--- | :--- |
| `PYD-001` | `@validator("field")` | `@field_validator("field")` + `@classmethod` | Auto (bump-pydantic) | `error` |
| `PYD-002` | `@root_validator` | `@model_validator(mode="before" \| "after")` | Manual | `error` |
| `PYD-003` | `model.dict()` | `model.model_dump()` | Auto | `error` |
| `PYD-004` | `model.json()` | `model.model_dump_json()` | Auto (check httpx/requests) | `error` |
| `PYD-005` | `Model.parse_obj(data)` | `Model.model_validate(data)` | Auto | `error` |
| `PYD-006` | `Model.parse_raw(raw)` | `Model.model_validate_json(raw)` | Auto | `error` |
| `PYD-007` | `from pydantic import BaseSettings` | `from pydantic_settings import BaseSettings` | Manual + add dep | `error` |
| `PYD-008` | `class Config:` | `model_config = ConfigDict(...)` | Auto | `error` |
| `PYD-009` | `Model.__fields__` | `Model.model_fields` | Manual | `warning` |
| `PYD-010` | `orm_mode = True` | `from_attributes=True` in `ConfigDict` | Auto | `warning` |
