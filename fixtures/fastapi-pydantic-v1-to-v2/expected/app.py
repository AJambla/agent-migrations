from decimal import Decimal
from types import SimpleNamespace

from fastapi import FastAPI
from fastapi.encoders import jsonable_encoder
from pydantic import BaseModel, ConfigDict, field_serializer, field_validator


class ItemIn(BaseModel):
    name: str

    @field_validator("name")
    @classmethod
    def not_blank(cls, value):
        if not value.strip():
            raise ValueError("name must not be blank")
        return value


class ItemOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    name: str
    price: Decimal

    @field_serializer("price")
    def serialize_price(self, value):
        return f"{value:.2f}"


app = FastAPI()


@app.post("/items", response_model=ItemOut)
def create_item(item: ItemIn):
    return SimpleNamespace(name=item.name, price=Decimal("1.20"))


@app.get("/encoded")
def encoded_item():
    item = ItemOut(name="book", price=Decimal("1.20"))
    return jsonable_encoder(item)
