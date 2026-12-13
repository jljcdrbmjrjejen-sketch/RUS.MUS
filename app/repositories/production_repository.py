# -*- coding: utf-8 -*-
"""Репозиторий производства и себестоимости."""
import sqlite3


def list_production_orders(conn: sqlite3.Connection):
    return conn.execute(
        """
        SELECT po.production_id, po.doc_no, po.production_date, po.qty,
               p.product_id, p.name AS product_name, p.unit,
               s.name AS specification_name
        FROM production_order po
        JOIN product p ON p.product_id = po.product_id
        LEFT JOIN specification s ON s.specification_id = po.specification_id
        ORDER BY po.production_date DESC, po.production_id DESC
        """
    ).fetchall()


def get_production_order(conn: sqlite3.Connection, production_id: int):
    return conn.execute(
        """
        SELECT po.production_id, po.doc_no, po.production_date, po.qty,
               p.product_id, p.name AS product_name, p.unit,
               s.name AS specification_name
        FROM production_order po
        JOIN product p ON p.product_id = po.product_id
        LEFT JOIN specification s ON s.specification_id = po.specification_id
        WHERE po.production_id = ?
        """,
        (production_id,),
    ).fetchone()


def list_production_materials(conn: sqlite3.Connection, production_id: int):
    return conn.execute(
        """
        SELECT pm.material_id, m.name, m.unit, pm.qty
        FROM production_material pm
        JOIN material m ON m.material_id = pm.material_id
        WHERE pm.production_id = ?
        ORDER BY m.name
        """,
        (production_id,),
    ).fetchall()


def product_cost(conn: sqlite3.Connection, product_id: int):
    return conn.execute(
        "SELECT * FROM v_product_cost WHERE product_id = ?", (product_id,)
    ).fetchone()
