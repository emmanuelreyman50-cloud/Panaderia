"""Acceso a datos de mensajes de contacto."""

from __future__ import annotations

import sqlite3
from typing import Any

from app.utils.text import utc_now_iso


def create_message(
    connection: sqlite3.Connection,
    *,
    name: str,
    email: str,
    message: str,
) -> dict[str, Any]:
    cursor = connection.execute(
        """
        INSERT INTO contact_messages (name, email, message, created_at)
        VALUES (?, ?, ?, ?)
        """,
        (name, email, message, utc_now_iso()),
    )
    row = connection.execute(
        "SELECT * FROM contact_messages WHERE id = ?", (int(cursor.lastrowid),)
    ).fetchone()
    assert row is not None
    return dict(row)


def list_messages(
    connection: sqlite3.Connection, *, page: int, page_size: int
) -> dict[str, Any]:
    total = int(
        connection.execute("SELECT COUNT(*) FROM contact_messages").fetchone()[0]
    )
    rows = connection.execute(
        """
        SELECT * FROM contact_messages
        ORDER BY created_at DESC, id DESC
        LIMIT ? OFFSET ?
        """,
        (page_size, (page - 1) * page_size),
    ).fetchall()
    return {
        "items": [dict(row) for row in rows],
        "total": total,
        "page": page,
        "page_size": page_size,
        "total_pages": max(1, (total + page_size - 1) // page_size),
    }


def get_message(connection: sqlite3.Connection, message_id: int) -> dict[str, Any] | None:
    row = connection.execute(
        "SELECT * FROM contact_messages WHERE id = ?", (message_id,)
    ).fetchone()
    return dict(row) if row else None


def delete_message(connection: sqlite3.Connection, message_id: int) -> None:
    connection.execute("DELETE FROM contact_messages WHERE id = ?", (message_id,))


def count_messages(connection: sqlite3.Connection) -> int:
    return int(
        connection.execute("SELECT COUNT(*) FROM contact_messages").fetchone()[0]
    )


def recent_messages(
    connection: sqlite3.Connection, *, limit: int = 5
) -> list[dict[str, Any]]:
    rows = connection.execute(
        """
        SELECT * FROM contact_messages
        ORDER BY created_at DESC, id DESC
        LIMIT ?
        """,
        (limit,),
    ).fetchall()
    return [dict(row) for row in rows]


def messages_last_days(
    connection: sqlite3.Connection, *, days: int = 7
) -> list[dict[str, Any]]:
    rows = connection.execute(
        """
        SELECT substr(created_at, 1, 10) AS day, COUNT(*) AS count
        FROM contact_messages
        WHERE created_at >= strftime('%Y-%m-%dT%H:%M:%SZ', 'now', ?)
        GROUP BY substr(created_at, 1, 10)
        ORDER BY day ASC
        """,
        (f"-{days} days",),
    ).fetchall()
    return [dict(row) for row in rows]


def count_messages_since(connection: sqlite3.Connection, *, days: int = 7) -> int:
    return int(
        connection.execute(
            "SELECT COUNT(*) FROM contact_messages "
            "WHERE created_at >= strftime('%Y-%m-%dT%H:%M:%SZ', 'now', ?)",
            (f"-{days} days",),
        ).fetchone()[0]
    )
