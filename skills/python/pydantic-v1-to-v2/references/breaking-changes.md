# Breaking Changes — Pydantic v1 -> v2

Official guide: https://docs.pydantic.dev/latest/migration/

| Rule ID | Old API (v1) | New API (v2) | Auto / Manual | Severity |
| :--- | :--- | :--- | :--- | :--- |
| `PYD-001` | `@validator("field")` | `@field_validator("field")` + `@classmethod` | Auto (bump-pydantic) | `error` |
| `PYD-002` | `@root_validator` | `@model_validator(mode="before" \| "after")` | Manual | `error` |
| `PYD-003` | `model.dict()` | `model.model_dump()` | Auto | `error` |
| `PYD-004` | `model.json()` | `model.model_dump_json()` | Check the receiver first. Leave HTTP responses unchanged. | `error` for model calls, `warning` for likely HTTP responses |
| `PYD-005` | `Model.parse_obj(data)` | `Model.model_validate(data)` | Auto | `error` |
| `PYD-006` | `Model.parse_raw(raw)` | `Model.model_validate_json(raw)` | Auto | `error` |
| `PYD-007` | `from pydantic import BaseSettings` | `from pydantic_settings import BaseSettings` | Manual + add dep | `error` |
| `PYD-008` | `class Config:` | `model_config = ConfigDict(...)` | Auto | `error` |
| `PYD-009` | `Model.__fields__` | `Model.model_fields` | Manual | `warning` |
| `PYD-010` | `orm_mode = True` | `from_attributes=True` in `ConfigDict` | Auto | `warning` |
| `PYD-011` | `Model.from_orm(obj)` | `Model.model_validate(obj, from_attributes=True)` | Auto | `error` |
| `PYD-012` | `Model.parse_file(path)` | `Model.model_validate_json(Path(path).read_text())` | Manual | `error` |
| `PYD-013` | `Model.update_forward_refs()` | `Model.model_rebuild()` | Auto | `error` |
| `PYD-014` | `Model.schema()` / `Model.schema_json()` | `Model.model_json_schema()` | Auto | `warning` |
| `PYD-015` | `Model.construct(...)` | `Model.model_construct(...)` | Auto | `warning` |
| `PYD-016` | `model.copy(...)` | `model.model_copy(...)` | Auto (check stdlib `.copy()`) | `warning` |

References:
- Migration guide: https://docs.pydantic.dev/latest/migration/#changes-to-pydanticbasemodel
