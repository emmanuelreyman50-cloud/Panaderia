"""Acceso a datos de sesiones autenticadas."""

from __future__ import annotations

import sqlite3
from typing import Any


def create_session(
    connection: sqlite3.Connection,
    *,
    token_hash: str,
    csrf_token: str,
    created_at: int,
    expires_at: int,
) -> int:
    cursor = connection.execute(
        """
        INSERT INTO sessions (
            token_hash, csrf_token, created_at, last_activity_at, expires_at
        ) VALUES (?, ?, ?, ?, ?)
        """,
        (token_hash, csrf_token, created_at, created_at, expires_at),
    )
    return int(cursor.lastrowid)


def get_by_token_hash(
    connection: sqlite3.Connection, token_hash: str
) -> dict[str, Any] | None:
    row = connection.execute(
        "SELECT * FROM sessions WHERE token_hash = ?", (token_hash,)
    ).fetchone()
    return dict(row) if row else None


def touch_session(
    connection: sqlite3.Connection,
    session_id: int,
    *,
    now: int,
    expires_at: int,
) -> None:
    connection.execute(
        """
        UPDATE sessions
        SET last_activity_at = ?, expires_at = ?
        WHERE id = ?
        """,
        (now, expires_at, session_id),
    )


def delete_session(connection: sqlite3.Connection, session_id: int) -> None:
    connection.execute("DELETE FROM sessions WHERE id = ?", (session_id,))


def delete_by_token_hash(connection: sqlite3.Connection, token_hash: str) -> None:
    connection.execute("DELETE FROM sessions WHERE token_hash = ?", (token_hash,))


def delete_all_sessions(connection: sqlite3.Connection) -> None:
    connection.execute("DELETE FROM sessions")


def delete_expired(connection: sqlite3.Connection, now: int) -> None:
    connection.execute("DELETE FROM sessions WHERE expires_at <= ?", (now,))


def count_active(connection: sqlite3.Connection, now: int) -> int:
    return int(
        connection.execute(
            "SELECT COUNT(*) FROM sessions WHERE expires_at > ?", (now,)
        ).fetchone()[0]
    )
