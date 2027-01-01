from decimal import Decimal
from types import SimpleNamespace

from fastapi import FastAPI
from fastapi.encoders import jsonable_encoder
from pydantic.v1 import BaseModel, validator


class ItemIn(BaseModel):
    name: str

    @validator("name")
    def not_blank(cls, value):
        if not value.strip():
            raise TypeError("name must not be blank")
        return value


class ItemOut(BaseModel):
    name: str
    price: Decimal

    class Config:
        orm_mode = True


app = FastAPI()


@app.post("/items", response_model=ItemOut)
def create_item(item: ItemIn):
    return SimpleNamespace(name=item.name, price=Decimal("1.20"))


@app.get("/encoded")
def encoded_item():
    item = ItemOut(name="book", price=Decimal("1.20"))
    return jsonable_encoder(item, custom_encoder={Decimal: lambda value: f"{value:.2f}"})
