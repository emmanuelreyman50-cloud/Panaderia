"""Rutas administrativas de categorías."""

from __future__ import annotations

import sqlite3
from typing import Any

from fastapi import APIRouter, Depends, File, Form, UploadFile
from pydantic import BaseModel

from app.api.dependencies import get_db, get_settings, require_admin, verify_csrf
from app.config import Settings
from app.repositories import categories_repo
from app.services import category_service, serializers


router = APIRouter(
    prefix="/api/admin/categories",
    tags=["Administración de categorías"],
    dependencies=[Depends(require_admin)],
)


class StatusRequest(BaseModel):
    is_active: bool


def ok(data: Any) -> dict[str, Any]:
    return {"ok": True, "data": data}


@router.get("")
def list_categories(
    connection: sqlite3.Connection = Depends(get_db),
) -> dict[str, Any]:
    return ok(category_service.get_categories_admin(connection))


@router.get("/{category_id}")
def get_category(
    category_id: int,
    connection: sqlite3.Connection = Depends(get_db),
) -> dict[str, Any]:
    category = categories_repo.get_category_by_id(connection, category_id)
    if category is None:
        from app.errors import NotFoundError

        raise NotFoundError("La categoría no existe.")
    return ok(serializers.category_to_admin(category))


@router.post("", status_code=201, dependencies=[Depends(verify_csrf)])
async def create_category(
    name: str = Form(...),
    description: str = Form(""),
    is_active: bool = Form(True),
    image: UploadFile | None = File(None),
    settings: Settings = Depends(get_settings),
    connection: sqlite3.Connection = Depends(get_db),
) -> dict[str, Any]:
    return ok(
        await category_service.create_category(
            connection,
            settings,
            name=name,
            description=description,
            is_active=is_active,
            image=image,
        )
    )


@router.put("/{category_id}", dependencies=[Depends(verify_csrf)])
async def update_category(
    category_id: int,
    name: str = Form(...),
    description: str = Form(""),
    is_active: bool = Form(True),
    remove_image: bool = Form(False),
    image: UploadFile | None = File(None),
    settings: Settings = Depends(get_settings),
    connection: sqlite3.Connection = Depends(get_db),
) -> dict[str, Any]:
    return ok(
        await category_service.update_category(
            connection,
            settings,
            category_id,
            name=name,
            description=description,
            is_active=is_active,
            image=image,
            remove_image=remove_image,
        )
    )


@router.patch("/{category_id}/status", dependencies=[Depends(verify_csrf)])
def toggle_status(
    category_id: int,
    payload: StatusRequest,
    connection: sqlite3.Connection = Depends(get_db),
) -> dict[str, Any]:
    return ok(
        category_service.toggle_category_status(
            connection, category_id, payload.is_active
        )
    )


@router.post("/{category_id}/image", dependencies=[Depends(verify_csrf)])
async def upload_image(
    category_id: int,
    image: UploadFile | None = File(None),
    settings: Settings = Depends(get_settings),
    connection: sqlite3.Connection = Depends(get_db),
) -> dict[str, Any]:
    return ok(
        await category_service.set_category_image(
            connection, settings, category_id, image
        )
    )


@router.delete("/{category_id}/image", dependencies=[Depends(verify_csrf)])
def delete_image(
    category_id: int,
    settings: Settings = Depends(get_settings),
    connection: sqlite3.Connection = Depends(get_db),
) -> dict[str, Any]:
    return ok(
        category_service.delete_category_image(connection, settings, category_id)
    )


@router.delete("/{category_id}", dependencies=[Depends(verify_csrf)])
def delete_category(
    category_id: int,
    settings: Settings = Depends(get_settings),
    connection: sqlite3.Connection = Depends(get_db),
) -> dict[str, Any]:
    category_service.delete_category(connection, settings, category_id)
    return ok({"message": "Categoría eliminada permanentemente."})
