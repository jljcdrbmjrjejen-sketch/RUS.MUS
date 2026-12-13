# -*- coding: utf-8 -*-
"""Сервис производства."""
from ..domain.errors import NotFoundError
from ..repositories import production_repository


def list_production(conn):
    return production_repository.list_production_orders(conn)


def get_production(conn, production_id: int):
    order = production_repository.get_production_order(conn, production_id)
    if order is None:
        raise NotFoundError(f"Заказ на производство {production_id} не найден",
                            {"production_id": production_id})
    materials = production_repository.list_production_materials(conn, production_id)
    return order, materials
