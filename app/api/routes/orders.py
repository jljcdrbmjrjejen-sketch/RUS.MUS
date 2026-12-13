# -*- coding: utf-8 -*-
"""Методы для работы с заказами покупателя."""
from fastapi import APIRouter

from ...services import order_service
from ..dependencies import DbSession
from ..presenters import present_order, present_order_cost, present_order_summary
from ..response import ok
from ..schemas import OrderCreate

router = APIRouter(tags=["Заказы покупателя"])


@router.get("/orders", summary="Список заказов покупателя")
def list_orders(db: DbSession):
    rows = order_service.list_orders(db)
    return ok([present_order_summary(r) for r in rows], count=len(rows))


@router.get("/orders/{order_id}", summary="Заказ покупателя по коду")
def get_order(order_id: int, db: DbSession):
    order, lines, totals = order_service.get_order(db, order_id)
    return ok(present_order(order, lines, totals))


@router.get("/orders/{order_id}/cost", summary="Полная стоимость заказа (задание 3)")
def get_order_cost(order_id: int, db: DbSession):
    lines = order_service.get_order_cost(db, order_id)
    return ok(present_order_cost(order_id, lines))


@router.post("/orders", status_code=201, summary="Создание заказа покупателя")
def create_order(payload: OrderCreate, db: DbSession):
    order_id = order_service.create_order(db, payload)
    order, lines, totals = order_service.get_order(db, order_id)
    return ok(present_order(order, lines, totals))
