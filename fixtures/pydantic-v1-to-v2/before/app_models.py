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
