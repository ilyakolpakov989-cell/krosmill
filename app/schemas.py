"""
schemas.py — Pydantic-схемы (DTO), чтобы отделить внешний контракт API от ORM.

Мы даём отдельные модели:
- ProductCreate/Update для входящих данных,
- ProductOut для ответа,
- OrderCreate (+ OrderItemCreate внутри) — создание заказа,
- OrderOut (+ OrderItemOut) — ответ заказа, включая total_cents.
"""
from pydantic import BaseModel, Field, conint
from typing import List, Optional, Literal

# ----- Products -----

class ProductCreate(BaseModel):
    name: str = Field(min_length=1, max_length=200)
    price_cents: conint(ge=0) = 0
    stock: conint(ge=0) = 0

class ProductUpdate(BaseModel):
    name: Optional[str] = Field(default=None, min_length=1, max_length=200)
    price_cents: Optional[conint(ge=0)] = None
    stock: Optional[conint(ge=0)] = None

class ProductOut(BaseModel):
    id: int
    name: str
    price_cents: int
    stock: int

    class Config:
        from_attributes = True  # позволяет строить DTO из ORM-объекта


# ----- Orders -----

OrderStatus = Literal["new", "paid", "shipped", "cancelled"]

class OrderItemCreate(BaseModel):
    product_id: int
    quantity: conint(ge=1) = 1

class OrderCreate(BaseModel):
    customer_name: str = Field(min_length=1, max_length=200)
    items: List[OrderItemCreate] = Field(min_length=1)

class OrderItemOut(BaseModel):
    product_id: int
    quantity: int
    price_cents_snapshot: int
    line_total_cents: int  # quantity * price_cents_snapshot

class OrderOut(BaseModel):
    id: int
    customer_name: str
    status: OrderStatus
    items: List[OrderItemOut]
    total_cents: int

    class Config:
        from_attributes = True
