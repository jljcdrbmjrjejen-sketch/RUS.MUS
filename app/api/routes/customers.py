# -*- coding: utf-8 -*-
"""Методы для работы с заказчиками."""
from typing import Literal

from fastapi import APIRouter, Query

from ...services import customer_service
from ..dependencies import DbSession
from ..presenters import present_customer
from ..response import ok

router = APIRouter(tags=["Заказчики"])


@router.get("/customers", summary="Список заказчиков")
def list_customers(
    db: DbSession,
    role: Literal["all", "buyer", "salesman"] = Query("all", description="Роль заказчика"),
    search: str | None = Query(None, description="Поиск по наименованию, ИНН или адресу"),
    page: int = Query(1, ge=1, description="Номер страницы"),
    page_size: int = Query(20, ge=1, le=100, description="Размер страницы"),
):
    items, total = customer_service.list_customers(
        db, None if role == "all" else role, search, page, page_size
    )
    return ok([present_customer(r) for r in items], count=total, page=page, page_size=page_size)


@router.get("/customers/{customer_id}", summary="Заказчик по коду")
def get_customer(customer_id: str, db: DbSession):
    return ok(present_customer(customer_service.get_customer(db, customer_id)))
