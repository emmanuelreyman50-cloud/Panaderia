"""Acceso a datos de categorías mediante SQL explícito."""

from __future__ import annotations

import sqlite3
from typing import Any

from app.utils.text import utc_now_iso


def _row_to_dict(row: sqlite3.Row | None) -> dict[str, Any] | None:
    return dict(row) if row is not None else None


def list_categories(
    connection: sqlite3.Connection,
    *,
    active_only: bool = False,
) -> list[dict[str, Any]]:
    where = "WHERE c.is_active = 1" if active_only else ""
    rows = connection.execute(
        f"""
        SELECT c.*, COUNT(p.id) AS product_count
        FROM categories c
        LEFT JOIN products p ON p.category_id = c.id
        {where}
        GROUP BY c.id
        ORDER BY c.name COLLATE NOCASE ASC
        """
    ).fetchall()
    return [dict(row) for row in rows]


def get_category_by_id(
    connection: sqlite3.Connection, category_id: int
) -> dict[str, Any] | None:
    row = connection.execute(
        """
        SELECT c.*, COUNT(p.id) AS product_count
        FROM categories c
        LEFT JOIN products p ON p.category_id = c.id
        WHERE c.id = ?
        GROUP BY c.id
        """,
        (category_id,),
    ).fetchone()
    return _row_to_dict(row)


def get_category_by_slug(
    connection: sqlite3.Connection, slug: str
) -> dict[str, Any] | None:
    row = connection.execute(
        """
        SELECT c.*, COUNT(p.id) AS product_count
        FROM categories c
        LEFT JOIN products p ON p.category_id = c.id
        WHERE c.slug = ?
        GROUP BY c.id
        """,
        (slug,),
    ).fetchone()
    return _row_to_dict(row)


def name_exists(
    connection: sqlite3.Connection, name: str, *, exclude_id: int | None = None
) -> bool:
    if exclude_id is None:
        row = connection.execute(
            "SELECT 1 FROM categories WHERE name = ? COLLATE NOCASE", (name,)
        ).fetchone()
    else:
        row = connection.execute(
            "SELECT 1 FROM categories WHERE name = ? COLLATE NOCASE AND id != ?",
            (name, exclude_id),
        ).fetchone()
    return row is not None


def slug_exists(
    connection: sqlite3.Connection, slug: str, *, exclude_id: int | None = None
) -> bool:
    if exclude_id is None:
        row = connection.execute(
            "SELECT 1 FROM categories WHERE slug = ?", (slug,)
        ).fetchone()
    else:
        row = connection.execute(
            "SELECT 1 FROM categories WHERE slug = ? AND id != ?", (slug, exclude_id)
        ).fetchone()
    return row is not None


def create_category(
    connection: sqlite3.Connection,
    *,
    name: str,
    slug: str,
    description: str,
    image_path: str | None,
    is_active: bool,
) -> dict[str, Any]:
    now = utc_now_iso()
    cursor = connection.execute(
        """
        INSERT INTO categories (
            name, slug, description, image_path, is_active, created_at, updated_at
        ) VALUES (?, ?, ?, ?, ?, ?, ?)
        """,
        (name, slug, description, image_path, int(is_active), now, now),
    )
    category = get_category_by_id(connection, int(cursor.lastrowid))
    assert category is not None
    return category


def update_category(
    connection: sqlite3.Connection,
    category_id: int,
    *,
    name: str,
    slug: str,
    description: str,
    image_path: str | None,
    is_active: bool,
) -> dict[str, Any] | None:
    connection.execute(
        """
        UPDATE categories SET
            name = ?, slug = ?, description = ?, image_path = ?,
            is_active = ?, updated_at = ?
        WHERE id = ?
        """,
        (
            name,
            slug,
            description,
            image_path,
            int(is_active),
            utc_now_iso(),
            category_id,
        ),
    )
    return get_category_by_id(connection, category_id)


def update_category_status(
    connection: sqlite3.Connection, category_id: int, is_active: bool
) -> dict[str, Any] | None:
    connection.execute(
        "UPDATE categories SET is_active = ?, updated_at = ? WHERE id = ?",
        (int(is_active), utc_now_iso(), category_id),
    )
    return get_category_by_id(connection, category_id)


def update_category_image(
    connection: sqlite3.Connection, category_id: int, image_path: str | None
) -> dict[str, Any] | None:
    connection.execute(
        "UPDATE categories SET image_path = ?, updated_at = ? WHERE id = ?",
        (image_path, utc_now_iso(), category_id),
    )
    return get_category_by_id(connection, category_id)


def count_products(connection: sqlite3.Connection, category_id: int) -> int:
    return int(
        connection.execute(
            "SELECT COUNT(*) FROM products WHERE category_id = ?", (category_id,)
        ).fetchone()[0]
    )


def delete_category(connection: sqlite3.Connection, category_id: int) -> None:
    connection.execute("DELETE FROM categories WHERE id = ?", (category_id,))
