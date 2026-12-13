# -*- coding: utf-8 -*-
"""Сервис заказчиков."""
from ..domain.errors import NotFoundError
from ..repositories import customer_repository


def list_customers(conn, role=None, search=None, page=1, page_size=20):
    offset = (page - 1) * page_size
    items = customer_repository.list_customers(conn, role, search, page_size, offset)
    total = customer_repository.count_customers(conn, role, search)
    return items, total


def get_customer(conn, customer_id: str):
    row = customer_repository.get_customer(conn, customer_id)
    if row is None:
        raise NotFoundError(f"Заказчик с кодом {customer_id} не найден",
                            {"customer_id": customer_id})
    return row
