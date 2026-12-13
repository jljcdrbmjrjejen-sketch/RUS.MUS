# -*- coding: utf-8 -*-
"""Репозиторий заказов покупателя."""
import sqlite3

from ..config import settings


def list_orders(conn: sqlite3.Connection):
    return conn.execute(
        "SELECT * FROM v_order_cost ORDER BY order_date DESC, order_id DESC"
    ).fetchall()


def get_order(conn: sqlite3.Connection, order_id: int):
    return conn.execute(
        """
        SELECT o.order_id, o.doc_no, o.order_date, o.customer_id,
               c.name AS customer_name, o.executor_id, org.name AS executor_name
        FROM customer_order o
        JOIN customer c      ON c.customer_id = o.customer_id
        JOIN organization org ON org.organization_id = o.executor_id
        WHERE o.order_id = ?
        """,
        (order_id,),
    ).fetchone()


def get_order_totals(conn: sqlite3.Connection, order_id: int):
    return conn.execute("SELECT * FROM v_order_cost WHERE order_id = ?", (order_id,)).fetchone()


def list_order_lines(conn: sqlite3.Connection, order_id: int):
    return conn.execute(
        "SELECT * FROM v_order_line_cost WHERE order_id = ? ORDER BY line_no", (order_id,)
    ).fetchall()


def order_cost_lines(conn: sqlite3.Connection, order_id: int):
    """Задание 3: полная стоимость заказа (SQL хранится отдельным файлом)."""
    sql = (settings.queries_dir / "order_full_cost.sql").read_text(encoding="utf-8")
    return conn.execute(sql, {"order_id": order_id}).fetchall()


def current_sale_price(conn: sqlite3.Connection, product_id: int):
    row = conn.execute(
        """
        SELECT price FROM v_current_product_price
        WHERE product_id = ?
          AND price_type_id = (SELECT price_type_id FROM price_type WHERE code = 'SALE')
        """,
        (product_id,),
    ).fetchone()
    return row["price"] if row else None


def default_executor(conn: sqlite3.Connection):
    return conn.execute(
        "SELECT organization_id FROM organization ORDER BY organization_id LIMIT 1"
    ).fetchone()


def next_doc_no(conn: sqlite3.Connection) -> str:
    value = conn.execute(
        "SELECT COALESCE(MAX(CAST(doc_no AS INTEGER)), 0) + 1 FROM customer_order"
    ).fetchone()[0]
    return str(value)


def insert_order(conn: sqlite3.Connection, doc_no: str, order_date: str,
                 customer_id: str, executor_id: int) -> int:
    cur = conn.execute(
        """INSERT INTO customer_order(doc_no, order_date, customer_id, executor_id)
           VALUES (?, ?, ?, ?)""",
        (doc_no, order_date, customer_id, executor_id),
    )
    return cur.lastrowid


def insert_order_item(conn: sqlite3.Connection, order_id: int, line_no: int,
                      product_id: int, qty: float, sale_price: float) -> None:
    conn.execute(
        """INSERT INTO customer_order_item(order_id, line_no, product_id, qty, sale_price)
           VALUES (?, ?, ?, ?, ?)""",
        (order_id, line_no, product_id, qty, sale_price),
    )
