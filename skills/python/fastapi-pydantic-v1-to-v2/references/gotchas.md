# FastAPI-specific gotchas

## No mixed nested model generations

FastAPI 0.119.0–0.127.x temporarily allowed distinct v1 and v2 request and response
models in one endpoint, but Pydantic does not support nesting models of one
generation inside models of the other. FastAPI 0.128.0+ removed the bridge.
Convert complete connected model graphs and confirm schema generation.
[Pinned transition details](https://fastapi.tiangolo.com/how-to/migrate-from-pydantic-v1-to-pydantic-v2/).

## Validator TypeError does not become a validation error

Pydantic 1.x wrapped TypeError raised by validators as a ValidationError;
Pydantic 2.0+ no longer does. This can alter FastAPI's request-validation
response (and expose an unhandled server error). Use ValueError for intentional
invalid-input rejection, fix actual programming errors instead of swallowing them,
and test a negative request through TestClient. The migrated fixture rejects a
blank name using ValueError. [Pydantic 2.0 migration guide](https://docs.pydantic.dev/2.0/migration/#typeerror-is-no-longer-converted-to-validationerror-in-validators).

## Preserve the API's wire representation

With Pydantic 2.x on FastAPI 0.100.0+, custom model-field output may need a
Pydantic serializer rather than a call-time FastAPI custom encoder. For example,
if clients expect a decimal amount formatted to two places, implement that format
as a field serializer and assert it in the response JSON. Do not automatically
replace every `jsonable_encoder` call: it also handles non-model values.
[FastAPI encoder reference](https://fastapi.tiangolo.com/reference/encoders/);
[Pydantic 2.0 serialization docs](https://docs.pydantic.dev/2.0/usage/serialization/).

## Direct responses skip model validation/filtering

As in FastAPI before 0.100.0, FastAPI with Pydantic 2.x accepts a Response instance
directly without applying normal response-model filtering/conversion. Do not
switch to JSONResponse just to avoid a model migration failure; if a direct
response is intentional, assert the encoded content, media type and schema.
[FastAPI direct-response guide](https://fastapi.tiangolo.com/advanced/response-directly/).
