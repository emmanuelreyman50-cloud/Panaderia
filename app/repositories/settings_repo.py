"""Acceso a datos de la información general de la tienda."""

from __future__ import annotations

import sqlite3
from typing import Any

from app.utils.text import utc_now_iso


def get_settings(connection: sqlite3.Connection) -> dict[str, Any]:
    row = connection.execute("SELECT * FROM store_settings WHERE id = 1").fetchone()
    if row is None:
        raise RuntimeError("La información general de la tienda no está inicializada.")
    return dict(row)


def update_settings(
    connection: sqlite3.Connection,
    *,
    business_name: str,
    description: str,
    phone: str,
    email: str,
    address: str,
    facebook: str,
    instagram: str,
    whatsapp: str,
) -> dict[str, Any]:
    connection.execute(
        """
        UPDATE store_settings SET
            business_name = ?, description = ?, phone = ?, email = ?,
            address = ?, facebook = ?, instagram = ?, whatsapp = ?,
            updated_at = ?
        WHERE id = 1
        """,
        (
            business_name,
            description,
            phone,
            email,
            address,
            facebook,
            instagram,
            whatsapp,
            utc_now_iso(),
        ),
    )
    return get_settings(connection)


def set_logo(connection: sqlite3.Connection, logo_path: str | None) -> dict[str, Any]:
    connection.execute(
        "UPDATE store_settings SET logo_path = ?, updated_at = ? WHERE id = 1",
        (logo_path, utc_now_iso()),
    )
    return get_settings(connection)
