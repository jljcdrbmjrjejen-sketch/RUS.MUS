# -*- coding: utf-8 -*-
"""Зависимости FastAPI."""
import sqlite3
from typing import Annotated, Iterator

from fastapi import Depends

from ..db import get_connection


def get_db() -> Iterator[sqlite3.Connection]:
    conn = get_connection()
    try:
        yield conn
    finally:
        conn.close()


DbSession = Annotated[sqlite3.Connection, Depends(get_db)]
