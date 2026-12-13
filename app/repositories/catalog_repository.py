# -*- coding: utf-8 -*-
"""Репозиторий справочников продукции и материалов."""
import sqlite3

_PRODUCT_SQL = """
    SELECT p.product_id, p.code, p.name, p.unit, sale.price AS sale_price
    FROM product p
    LEFT JOIN v_current_product_price sale
           ON sale.product_id = p.product_id
          AND sale.price_type_id = (SELECT price_type_id FROM price_type WHERE code = 'SALE')
"""

_MATERIAL_SQL = """
    SELECT m.material_id, m.code, m.name, m.unit, sale.price AS sale_price
    FROM material m
    LEFT JOIN v_current_material_price sale
           ON sale.material_id = m.material_id
          AND sale.price_type_id = (SELECT price_type_id FROM price_type WHERE code = 'SALE')
"""


def list_products(conn: sqlite3.Connection):
    return conn.execute(_PRODUCT_SQL + " ORDER BY p.name").fetchall()


def get_product(conn: sqlite3.Connection, product_id: int):
    return conn.execute(_PRODUCT_SQL + " WHERE p.product_id = ?", (product_id,)).fetchone()


def list_materials(conn: sqlite3.Connection):
    return conn.execute(_MATERIAL_SQL + " ORDER BY m.name").fetchall()


def get_material(conn: sqlite3.Connection, material_id: int):
    return conn.execute(_MATERIAL_SQL + " WHERE m.material_id = ?", (material_id,)).fetchone()
