# -*- coding: utf-8 -*-
"""Схемы запросов API (валидация входных данных)."""
from datetime import date

from pydantic import BaseModel, Field


class OrderItemCreate(BaseModel):
    product_id: int = Field(gt=0, description="Код продукции", examples=[1])
    qty: float = Field(gt=0, description="Количество продукции", examples=[2])
    sale_price: float | None = Field(
        default=None, ge=0,
        description="Цена продажи; если не указана, берётся из прайс-листа",
    )


class OrderCreate(BaseModel):
    customer_id: str = Field(min_length=1, max_length=9,
                             description="Код заказчика", examples=["000000010"])
    order_date: date | None = Field(default=None, description="Дата заказа (по умолчанию — сегодня)")
    items: list[OrderItemCreate] = Field(min_length=1, description="Строки заказа")
