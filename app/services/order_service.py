# -*- coding: utf-8 -*-
"""Сервис заказов покупателя."""
from datetime import date

from ..domain.errors import BusinessValidationError, NotFoundError
from ..repositories import catalog_repository, customer_repository, order_repository


def list_orders(conn):
    return order_repository.list_orders(conn)


def get_order(conn, order_id: int):
    order = order_repository.get_order(conn, order_id)
    if order is None:
        raise NotFoundError(f"Заказ покупателя {order_id} не найден", {"order_id": order_id})
    lines = order_repository.list_order_lines(conn, order_id)
    totals = order_repository.get_order_totals(conn, order_id)
    return order, lines, totals


def get_order_cost(conn, order_id: int):
    if order_repository.get_order(conn, order_id) is None:
        raise NotFoundError(f"Заказ покупателя {order_id} не найден", {"order_id": order_id})
    return order_repository.order_cost_lines(conn, order_id)


def create_order(conn, data):
    if customer_repository.get_customer(conn, data.customer_id) is None:
        raise BusinessValidationError("Заказчик не найден", {"customer_id": data.customer_id})

    executor = order_repository.default_executor(conn)
    if executor is None:
        raise BusinessValidationError("Не настроена организация-исполнитель")

    order_date = (data.order_date or date.today()).isoformat()
    doc_no = order_repository.next_doc_no(conn)

    # Транзакция: заказ сохраняется целиком или не сохраняется вовсе.
    with conn:
        order_id = order_repository.insert_order(
            conn, doc_no, order_date, data.customer_id, executor["organization_id"]
        )
        for line_no, item in enumerate(data.items, start=1):
            if catalog_repository.get_product(conn, item.product_id) is None:
                raise BusinessValidationError("Продукция не найдена",
                                              {"product_id": item.product_id})
            price = item.sale_price
            if price is None:
                price = order_repository.current_sale_price(conn, item.product_id)
            if price is None:
                raise BusinessValidationError("Для продукции не задана цена",
                                              {"product_id": item.product_id})
            order_repository.insert_order_item(conn, order_id, line_no,
                                               item.product_id, item.qty, price)
    return order_id
