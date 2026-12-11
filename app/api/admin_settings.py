"""Rutas administrativas de información general y logo."""

from __future__ import annotations

import sqlite3
from typing import Any

from fastapi import APIRouter, Depends, File, UploadFile

from app.api.dependencies import get_db, get_settings, require_admin, verify_csrf
from app.config import Settings
from app.schemas.commerce import StoreSettingsRequest
from app.services import settings_service


router = APIRouter(
    prefix="/api/admin/settings",
    tags=["Configuración de la tienda"],
    dependencies=[Depends(require_admin)],
)


def ok(data: Any) -> dict[str, Any]:
    return {"ok": True, "data": data}


@router.get("")
def get_store_settings(
    connection: sqlite3.Connection = Depends(get_db),
) -> dict[str, Any]:
    return ok(settings_service.get_settings(connection))


@router.put("", dependencies=[Depends(verify_csrf)])
def update_store_settings(
    payload: StoreSettingsRequest,
    connection: sqlite3.Connection = Depends(get_db),
) -> dict[str, Any]:
    return ok(
        settings_service.update_settings(
            connection,
            business_name=payload.business_name,
            description=payload.description,
            phone=payload.phone,
            email=payload.email,
            address=payload.address,
            facebook=payload.facebook,
            instagram=payload.instagram,
            whatsapp=payload.whatsapp,
        )
    )


@router.post("/logo", dependencies=[Depends(verify_csrf)])
async def upload_logo(
    logo: UploadFile | None = File(None),
    settings: Settings = Depends(get_settings),
    connection: sqlite3.Connection = Depends(get_db),
) -> dict[str, Any]:
    return ok(await settings_service.update_logo(connection, settings, logo))


@router.delete("/logo", dependencies=[Depends(verify_csrf)])
def delete_logo(
    settings: Settings = Depends(get_settings),
    connection: sqlite3.Connection = Depends(get_db),
) -> dict[str, Any]:
    return ok(settings_service.delete_logo(connection, settings))
