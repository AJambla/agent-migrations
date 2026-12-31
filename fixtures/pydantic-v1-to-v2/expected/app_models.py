from pydantic import BaseModel, ConfigDict, field_validator, model_validator
from pydantic_settings import BaseSettings


class AppSettings(BaseSettings):
    env: str = "dev"


class User(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    name: str
    email: str
    nickname: str | None = None

    @field_validator("email")
    @classmethod
    def check_email(cls, v: str) -> str:
        if "@" not in v:
            raise ValueError("invalid email")
        return v

    @model_validator(mode="after")
    def check_model(self) -> "User":
        return self


raw = User.model_validate({"name": "Ada", "email": "ada@example.com"})
payload = raw.model_dump()
serialized = raw.model_dump_json()
restored = User.model_validate_json(serialized)
