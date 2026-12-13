# -*- coding: utf-8 -*-
"""Репозиторий заказчиков."""
import sqlite3


def _filter(role: str | None, search: str | None):
    clauses, params = [], []
    if role == "buyer":
        clauses.append("is_buyer = 1")
    elif role == "salesman":
        clauses.append("is_salesman = 1")
    if search:
        clauses.append("(name LIKE ? OR inn LIKE ? OR address LIKE ?)")
        like = f"%{search}%"
        params += [like, like, like]
    where = (" WHERE " + " AND ".join(clauses)) if clauses else ""
    return where, params


def list_customers(conn: sqlite3.Connection, role=None, search=None, limit=20, offset=0):
    where, params = _filter(role, search)
    sql = f"SELECT * FROM customer{where} ORDER BY name LIMIT ? OFFSET ?"
    return conn.execute(sql, [*params, limit, offset]).fetchall()


def count_customers(conn: sqlite3.Connection, role=None, search=None) -> int:
    where, params = _filter(role, search)
    return conn.execute(f"SELECT COUNT(*) FROM customer{where}", params).fetchone()[0]


def get_customer(conn: sqlite3.Connection, customer_id: str):
    return conn.execute("SELECT * FROM customer WHERE customer_id = ?", (customer_id,)).fetchone()
