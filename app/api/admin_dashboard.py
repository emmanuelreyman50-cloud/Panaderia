"""Rutas administrativas de mensajes y dashboard."""

from __future__ import annotations

import sqlite3
from typing import Any

from fastapi import APIRouter, Depends, Query

from app.api.dependencies import get_db, require_admin, verify_csrf
from app.services import dashboard_service, message_service


router = APIRouter(
    prefix="/api/admin",
    tags=["Panel administrativo"],
    dependencies=[Depends(require_admin)],
)


def ok(data: Any) -> dict[str, Any]:
    return {"ok": True, "data": data}


@router.get("/dashboard")
def dashboard(connection: sqlite3.Connection = Depends(get_db)) -> dict[str, Any]:
    return ok(dashboard_service.dashboard_data(connection))


@router.get("/messages")
def list_messages(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=15, ge=1, le=60),
    connection: sqlite3.Connection = Depends(get_db),
) -> dict[str, Any]:
    return ok(
        message_service.list_messages(
            connection, page=page, page_size=page_size
        )
    )


@router.delete("/messages/{message_id}", dependencies=[Depends(verify_csrf)])
def delete_message(
    message_id: int,
    connection: sqlite3.Connection = Depends(get_db),
) -> dict[str, Any]:
    message_service.delete_message(connection, message_id)
    return ok({"message": "Mensaje eliminado permanentemente."})
