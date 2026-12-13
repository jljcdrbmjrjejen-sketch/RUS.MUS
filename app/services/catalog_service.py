# -*- coding: utf-8 -*-
"""Сервис справочников продукции и материалов."""
from ..domain.errors import NotFoundError
from ..repositories import catalog_repository, production_repository


def list_products(conn):
    return catalog_repository.list_products(conn)


def get_product(conn, product_id: int):
    row = catalog_repository.get_product(conn, product_id)
    if row is None:
        raise NotFoundError(f"Продукция с кодом {product_id} не найдена",
                            {"product_id": product_id})
    return row


def list_materials(conn):
    return catalog_repository.list_materials(conn)


def get_product_cost(conn, product_id: int):
    get_product(conn, product_id)  # проверка существования
    row = production_repository.product_cost(conn, product_id)
    if row is None:
        raise NotFoundError(f"Себестоимость продукции {product_id} не найдена")
    return row
