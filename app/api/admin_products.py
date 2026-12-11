"""Rutas administrativas de productos."""

from __future__ import annotations

import sqlite3
from typing import Any

from fastapi import APIRouter, Depends, File, Form, Query, UploadFile
from pydantic import BaseModel

from app.api.dependencies import get_db, get_settings, require_admin, verify_csrf
from app.config import Settings
from app.repositories import products_repo
from app.services import product_service, serializers


router = APIRouter(
    prefix="/api/admin/products",
    tags=["Administración de productos"],
    dependencies=[Depends(require_admin)],
)


class StatusRequest(BaseModel):
    is_active: bool


def ok(data: Any) -> dict[str, Any]:
    return {"ok": True, "data": data}


@router.get("")
def list_products(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=15, ge=1, le=60),
    search: str = Query(default="", max_length=100),
    category_id: int | None = Query(default=None, ge=1),
    status: str = Query(default="", pattern="^(|active|inactive)$"),
    connection: sqlite3.Connection = Depends(get_db),
) -> dict[str, Any]:
    return ok(
        product_service.list_admin_products(
            connection,
            page=page,
            page_size=page_size,
            search=search.strip(),
            category_id=category_id,
            status=status,
        )
    )


@router.get("/{product_id}")
def get_product(
    product_id: int,
    connection: sqlite3.Connection = Depends(get_db),
) -> dict[str, Any]:
    product = products_repo.get_product_by_id(connection, product_id)
    if product is None:
        from app.errors import NotFoundError

        raise NotFoundError("El producto no existe.")
    return ok(serializers.product_to_admin(product))


@router.post("", status_code=201, dependencies=[Depends(verify_csrf)])
async def create_product(
    name: str = Form(...),
    description: str = Form(...),
    price: int = Form(...),
    category_id: int = Form(...),
    is_active: bool = Form(True),
    image: UploadFile | None = File(None),
    settings: Settings = Depends(get_settings),
    connection: sqlite3.Connection = Depends(get_db),
) -> dict[str, Any]:
    product = await product_service.create_product(
        connection,
        settings,
        name=name,
        description=description,
        price=price,
        category_id=category_id,
        is_active=is_active,
        image=image,
    )
    return ok(product)


@router.put("/{product_id}", dependencies=[Depends(verify_csrf)])
async def update_product(
    product_id: int,
    name: str = Form(...),
    description: str = Form(...),
    price: int = Form(...),
    category_id: int = Form(...),
    is_active: bool = Form(True),
    remove_image: bool = Form(False),
    image: UploadFile | None = File(None),
    settings: Settings = Depends(get_settings),
    connection: sqlite3.Connection = Depends(get_db),
) -> dict[str, Any]:
    product = await product_service.update_product(
        connection,
        settings,
        product_id,
        name=name,
        description=description,
        price=price,
        category_id=category_id,
        is_active=is_active,
        image=image,
        remove_image=remove_image,
    )
    return ok(product)


@router.patch("/{product_id}/status", dependencies=[Depends(verify_csrf)])
def toggle_status(
    product_id: int,
    payload: StatusRequest,
    connection: sqlite3.Connection = Depends(get_db),
) -> dict[str, Any]:
    return ok(
        product_service.toggle_product_status(
            connection, product_id, payload.is_active
        )
    )


@router.post("/{product_id}/image", dependencies=[Depends(verify_csrf)])
async def upload_image(
    product_id: int,
    image: UploadFile | None = File(None),
    settings: Settings = Depends(get_settings),
    connection: sqlite3.Connection = Depends(get_db),
) -> dict[str, Any]:
    return ok(
        await product_service.set_product_image(
            connection, settings, product_id, image
        )
    )


@router.delete("/{product_id}/image", dependencies=[Depends(verify_csrf)])
def delete_image(
    product_id: int,
    settings: Settings = Depends(get_settings),
    connection: sqlite3.Connection = Depends(get_db),
) -> dict[str, Any]:
    return ok(
        product_service.delete_product_image(connection, settings, product_id)
    )


@router.delete("/{product_id}", dependencies=[Depends(verify_csrf)])
def delete_product(
    product_id: int,
    settings: Settings = Depends(get_settings),
    connection: sqlite3.Connection = Depends(get_db),
) -> dict[str, Any]:
    product_service.delete_product(connection, settings, product_id)
    return ok({"message": "Producto eliminado permanentemente."})
