# -*- coding: utf-8 -*-
"""Методы справочников продукции и материалов."""
from fastapi import APIRouter

from ...services import catalog_service
from ..dependencies import DbSession
from ..presenters import present_material, present_product, present_product_cost
from ..response import ok

router = APIRouter(tags=["Справочники"])


@router.get("/products", summary="Список продукции")
def list_products(db: DbSession):
    rows = catalog_service.list_products(db)
    return ok([present_product(r) for r in rows], count=len(rows))


@router.get("/products/{product_id}", summary="Продукция по коду")
def get_product(product_id: int, db: DbSession):
    return ok(present_product(catalog_service.get_product(db, product_id)))


@router.get("/products/{product_id}/cost", summary="Себестоимость продукции")
def get_product_cost(product_id: int, db: DbSession):
    return ok(present_product_cost(catalog_service.get_product_cost(db, product_id)))


@router.get("/materials", summary="Список материалов")
def list_materials(db: DbSession):
    rows = catalog_service.list_materials(db)
    return ok([present_material(r) for r in rows], count=len(rows))
