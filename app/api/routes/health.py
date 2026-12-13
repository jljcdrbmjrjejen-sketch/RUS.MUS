# -*- coding: utf-8 -*-
"""Служебные методы API."""
from fastapi import APIRouter

from ..dependencies import DbSession
from ..response import ok

router = APIRouter(tags=["Служебные"])


@router.get("/health", summary="Проверка работоспособности API и БД")
def health(db: DbSession):
    db.execute("SELECT 1")
    return ok({"status": "Работает", "database": "Подключена", "version": "1.0.0"})
