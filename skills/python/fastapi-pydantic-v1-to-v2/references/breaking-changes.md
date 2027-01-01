# FastAPI / Pydantic v1 to v2 breaking changes

The target is Pydantic 2.x on a compatible FastAPI release. Scan findings are
migration signals, not assertions about an application's installed versions.

| Rule | Affected versions | What to change | Official source |
| :--- | :--- | :--- | :--- |
| FAPI-001 | FastAPI 0.119.0–0.127.x bridge for Pydantic v1 models; removed in 0.128.0 | Replace route models inheriting from `pydantic.v1.BaseModel` with v2 models, including all nested fields. Keep the declared `response_model` and request annotations. | [FastAPI migration guide](https://fastapi.tiangolo.com/how-to/migrate-from-pydantic-v1-to-pydantic-v2/) |
| FAPI-002 | Pydantic 1.x → 2.0+ | Change `class Config: orm_mode = True` to `model_config = ConfigDict(from_attributes=True)` in models used for attribute-based API responses. | [Pydantic 2.0 config changes](https://docs.pydantic.dev/2.0/migration/#changes-to-config) |
| FAPI-003 | FastAPI 0.100.0+ with Pydantic 2.x | Review calls to `jsonable_encoder(..., custom_encoder=...)`. A v2 BaseModel is dumped in JSON mode before FastAPI recursively handles the result. Use `@field_serializer` or `@model_serializer` for custom model-field serialization. Custom encoders for standalone non-model objects remain supported. (Advisory.) | [FastAPI encoder implementation](https://fastapi.tiangolo.com/reference/encoders/#fastapi.encoders.jsonable_encoder); [Pydantic 2.0 serialization changes](https://docs.pydantic.dev/2.0/migration/#changes-to-pydanticbasemodel) |
| FAPI-004 | Pydantic 1.x → 2.0+ | Replace v1 validators in endpoint-facing models with `@field_validator` and `@model_validator`. Check signatures, pre/post timing, default validation and HTTP error behavior. | [Pydantic 2.0 validators](https://docs.pydantic.dev/2.0/migration/#changes-to-validators) |

## Attribute-based responses

For a Pydantic 1.x model used as an API response:

```python
class ItemOut(BaseModel):
    name: str

    class Config:
        orm_mode = True
```

On Pydantic 2.x:

```python
from pydantic import BaseModel, ConfigDict

class ItemOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    name: str
```

Keep response filtering by FastAPI and test serialization of actual ORM-like
objects; see the [FastAPI response-model guide](https://fastapi.tiangolo.com/tutorial/response-model/).
