# -*- coding: utf-8 -*-
"""Подключение к базе данных SQLite."""
import sqlite3

from .config import settings


def get_connection() -> sqlite3.Connection:
    """Новое соединение с включённой проверкой внешних ключей."""
    if not settings.db_path.exists():
        raise FileNotFoundError(
            f"База данных не найдена: {settings.db_path}. Запустите scripts/init_db.py"
        )
    conn = sqlite3.connect(str(settings.db_path), check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn
