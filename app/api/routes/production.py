# -*- coding: utf-8 -*-
"""Методы для работы с производством."""
from fastapi import APIRouter

from ...services import production_service
from ..dependencies import DbSession
from ..presenters import present_production, present_production_material
from ..response import ok

router = APIRouter(tags=["Производство"])


@router.get("/production", summary="Список заказов на производство")
def list_production(db: DbSession):
    rows = production_service.list_production(db)
    return ok([present_production(r) for r in rows], count=len(rows))


@router.get("/production/{production_id}", summary="Заказ на производство по коду")
def get_production(production_id: int, db: DbSession):
    order, materials = production_service.get_production(db, production_id)
    data = {
        **present_production(order),
        "materials": [present_production_material(m) for m in materials],
    }
    return ok(data)
