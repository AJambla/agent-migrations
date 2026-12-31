from pydantic import (
    BaseModel,
    BaseSettings,
    root_validator,
    validator,
)


class AppSettings(BaseSettings):
    env: str = "dev"


class User(BaseModel):
    name: str
    email: str
    nickname: str | None

    class Config:
        orm_mode = True

    @validator("email")
    def check_email(cls, v: str) -> str:
        if "@" not in v:
            raise ValueError("invalid email")
        return v

    @root_validator
    def check_model(cls, values: dict) -> dict:
        return values


raw = User.parse_obj({"name": "Ada", "email": "ada@example.com"})
payload = raw.dict()
serialized = raw.json()
restored = User.parse_raw(serialized)
from_db = User.from_orm(raw)
from_disk = User.parse_file("user.json")
User.update_forward_refs()
schema = User.schema()
unchecked = User.construct(name="Ada", email="ada@example.com")
cloned = raw.copy()
