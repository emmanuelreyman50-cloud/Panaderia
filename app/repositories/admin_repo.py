"""Acceso a datos del administrador único."""

from __future__ import annotations

import sqlite3
from typing import Any

from app.utils.text import utc_now_iso


def count_admins(connection: sqlite3.Connection) -> int:
    return int(connection.execute("SELECT COUNT(*) FROM admin_users").fetchone()[0])


def get_admin(connection: sqlite3.Connection) -> dict[str, Any] | None:
    row = connection.execute(
        "SELECT * FROM admin_users ORDER BY id LIMIT 1"
    ).fetchone()
    return dict(row) if row else None


def get_admin_by_email(connection: sqlite3.Connection, email: str) -> dict[str, Any] | None:
    row = connection.execute(
        "SELECT * FROM admin_users WHERE email = ? COLLATE NOCASE", (email,)
    ).fetchone()
    return dict(row) if row else None


def create_admin(
    connection: sqlite3.Connection,
    *,
    email: str,
    password_hash: str,
    recovery_code_hash: str,
) -> int:
    now = utc_now_iso()
    cursor = connection.execute(
        """
        INSERT INTO admin_users (
            email, password_hash, recovery_code_hash, recovery_used,
            recovery_generated_at, created_at, password_updated_at
        ) VALUES (?, ?, ?, 0, ?, ?, ?)
        """,
        (email, password_hash, recovery_code_hash, now, now, now),
    )
    return int(cursor.lastrowid)


def update_password(connection: sqlite3.Connection, admin_id: int, password_hash: str) -> None:
    connection.execute(
        """
        UPDATE admin_users
        SET password_hash = ?, password_updated_at = ?
        WHERE id = ?
        """,
        (password_hash, utc_now_iso(), admin_id),
    )


def update_recovery_code(
    connection: sqlite3.Connection,
    admin_id: int,
    recovery_code_hash: str,
) -> None:
    connection.execute(
        """
        UPDATE admin_users
        SET recovery_code_hash = ?, recovery_used = 0, recovery_generated_at = ?
        WHERE id = ?
        """,
        (recovery_code_hash, utc_now_iso(), admin_id),
    )


def consume_recovery_code(
    connection: sqlite3.Connection,
    admin_id: int,
    *,
    password_hash: str,
) -> bool:
    """Actualiza contraseña y marca el código como usado de forma atómica."""

    cursor = connection.execute(
        """
        UPDATE admin_users
        SET password_hash = ?, recovery_used = 1, password_updated_at = ?
        WHERE id = ? AND recovery_used = 0
        """,
        (password_hash, utc_now_iso(), admin_id),
    )
    return cursor.rowcount == 1
