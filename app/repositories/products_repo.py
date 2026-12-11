"""Acceso a datos de productos mediante SQL explícito y parametrizado."""

from __future__ import annotations

import sqlite3
from typing import Any

from app.utils.text import utc_now_iso


def _escape_like(value: str) -> str:
    return value.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")


def _product_select() -> str:
    return """
        SELECT p.*, c.name AS category_name, c.slug AS category_slug,
               c.is_active AS category_is_active
        FROM products p
        JOIN categories c ON c.id = p.category_id
    """


def _row_to_dict(row: sqlite3.Row | None) -> dict[str, Any] | None:
    return dict(row) if row is not None else None


def list_public_products(
    connection: sqlite3.Connection,
    *,
    page: int,
    page_size: int,
    search: str = "",
    category_slug: str = "",
) -> dict[str, Any]:
    where: list[str] = []
    params: list[Any] = []
    if search:
        pattern = f"%{_escape_like(search)}%"
        where.append(
            "(p.name LIKE ? ESCAPE '\\' OR p.description LIKE ? ESCAPE '\\')"
        )
        params.extend([pattern, pattern])
    if category_slug:
        where.append("c.slug = ?")
        params.append(category_slug)

    where_sql = f"WHERE {' AND '.join(where)}" if where else ""
    total = int(
        connection.execute(
            f"""
            SELECT COUNT(*)
            FROM products p
            JOIN categories c ON c.id = p.category_id
            {where_sql}
            """,
            params,
        ).fetchone()[0]
    )

    offset = (page - 1) * page_size
    rows = connection.execute(
        f"""
        {_product_select()}
        {where_sql}
        ORDER BY p.is_active DESC, p.created_at DESC, p.id DESC
        LIMIT ? OFFSET ?
        """,
        [*params, page_size, offset],
    ).fetchall()

    return {
        "items": [dict(row) for row in rows],
        "total": total,
        "page": page,
        "page_size": page_size,
        "total_pages": max(1, (total + page_size - 1) // page_size),
    }


def featured_products(
    connection: sqlite3.Connection, *, limit: int = 8
) -> list[dict[str, Any]]:
    rows = connection.execute(
        f"""
        {_product_select()}
        WHERE p.is_active = 1
        ORDER BY p.created_at DESC, p.id DESC
        LIMIT ?
        """,
        (limit,),
    ).fetchall()
    return [dict(row) for row in rows]


def related_products(
    connection: sqlite3.Connection,
    *,
    product_id: int,
    category_id: int,
    limit: int = 4,
) -> list[dict[str, Any]]:
    rows = connection.execute(
        f"""
        {_product_select()}
        WHERE p.category_id = ? AND p.id != ? AND p.is_active = 1
        ORDER BY p.created_at DESC, p.id DESC
        LIMIT ?
        """,
        (category_id, product_id, limit),
    ).fetchall()
    return [dict(row) for row in rows]


def list_admin_products(
    connection: sqlite3.Connection,
    *,
    page: int,
    page_size: int,
    search: str = "",
    category_id: int | None = None,
    status: str = "",
) -> dict[str, Any]:
    where: list[str] = []
    params: list[Any] = []
    if search:
        pattern = f"%{_escape_like(search)}%"
        where.append(
            "(p.name LIKE ? ESCAPE '\\' OR p.description LIKE ? ESCAPE '\\')"
        )
        params.extend([pattern, pattern])
    if category_id is not None:
        where.append("p.category_id = ?")
        params.append(category_id)
    if status == "active":
        where.append("p.is_active = 1")
    elif status == "inactive":
        where.append("p.is_active = 0")

    where_sql = f"WHERE {' AND '.join(where)}" if where else ""
    total = int(
        connection.execute(
            f"SELECT COUNT(*) FROM products p {where_sql}", params
        ).fetchone()[0]
    )
    offset = (page - 1) * page_size
    rows = connection.execute(
        f"""
        {_product_select()}
        {where_sql}
        ORDER BY p.created_at DESC, p.id DESC
        LIMIT ? OFFSET ?
        """,
        [*params, page_size, offset],
    ).fetchall()
    return {
        "items": [dict(row) for row in rows],
        "total": total,
        "page": page,
        "page_size": page_size,
        "total_pages": max(1, (total + page_size - 1) // page_size),
    }


def get_product_by_id(
    connection: sqlite3.Connection, product_id: int
) -> dict[str, Any] | None:
    row = connection.execute(
        f"{_product_select()} WHERE p.id = ?", (product_id,)
    ).fetchone()
    return _row_to_dict(row)


def get_product_by_slug(
    connection: sqlite3.Connection, slug: str
) -> dict[str, Any] | None:
    row = connection.execute(
        f"{_product_select()} WHERE p.slug = ?", (slug,)
    ).fetchone()
    return _row_to_dict(row)


def slug_exists(
    connection: sqlite3.Connection, slug: str, *, exclude_id: int | None = None
) -> bool:
    if exclude_id is None:
        row = connection.execute(
            "SELECT 1 FROM products WHERE slug = ?", (slug,)
        ).fetchone()
    else:
        row = connection.execute(
            "SELECT 1 FROM products WHERE slug = ? AND id != ?", (slug, exclude_id)
        ).fetchone()
    return row is not None


def create_product(
    connection: sqlite3.Connection,
    *,
    name: str,
    slug: str,
    description: str,
    price_cop: int,
    category_id: int,
    image_path: str | None,
    is_active: bool,
) -> dict[str, Any]:
    now = utc_now_iso()
    cursor = connection.execute(
        """
        INSERT INTO products (
            name, slug, description, price_cop, category_id,
            image_path, is_active, created_at, updated_at
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            name,
            slug,
            description,
            price_cop,
            category_id,
            image_path,
            int(is_active),
            now,
            now,
        ),
    )
    product = get_product_by_id(connection, int(cursor.lastrowid))
    assert product is not None
    return product


def update_product(
    connection: sqlite3.Connection,
    product_id: int,
    *,
    name: str,
    slug: str,
    description: str,
    price_cop: int,
    category_id: int,
    image_path: str | None,
    is_active: bool,
) -> dict[str, Any] | None:
    connection.execute(
        """
        UPDATE products SET
            name = ?, slug = ?, description = ?, price_cop = ?,
            category_id = ?, image_path = ?, is_active = ?, updated_at = ?
        WHERE id = ?
        """,
        (
            name,
            slug,
            description,
            price_cop,
            category_id,
            image_path,
            int(is_active),
            utc_now_iso(),
            product_id,
        ),
    )
    return get_product_by_id(connection, product_id)


def update_product_status(
    connection: sqlite3.Connection, product_id: int, is_active: bool
) -> dict[str, Any] | None:
    connection.execute(
        "UPDATE products SET is_active = ?, updated_at = ? WHERE id = ?",
        (int(is_active), utc_now_iso(), product_id),
    )
    return get_product_by_id(connection, product_id)


def update_product_image(
    connection: sqlite3.Connection, product_id: int, image_path: str | None
) -> dict[str, Any] | None:
    connection.execute(
        "UPDATE products SET image_path = ?, updated_at = ? WHERE id = ?",
        (image_path, utc_now_iso(), product_id),
    )
    return get_product_by_id(connection, product_id)


def delete_product(connection: sqlite3.Connection, product_id: int) -> None:
    connection.execute("DELETE FROM products WHERE id = ?", (product_id,))


def count_products(connection: sqlite3.Connection) -> dict[str, int]:
    row = connection.execute(
        """
        SELECT
            COUNT(*) AS total,
            COALESCE(SUM(CASE WHEN is_active = 1 THEN 1 ELSE 0 END), 0) AS active,
            COALESCE(SUM(CASE WHEN is_active = 0 THEN 1 ELSE 0 END), 0) AS inactive
        FROM products
        """
    ).fetchone()
    assert row is not None
    return {"total": int(row["total"]), "active": int(row["active"]), "inactive": int(row["inactive"])}


def category_distribution(connection: sqlite3.Connection) -> list[dict[str, Any]]:
    rows = connection.execute(
        """
        SELECT c.name, COUNT(p.id) AS count
        FROM categories c
        LEFT JOIN products p ON p.category_id = c.id
        GROUP BY c.id
        ORDER BY count DESC, c.name COLLATE NOCASE ASC
        """
    ).fetchall()
    return [dict(row) for row in rows]


def recent_products(
    connection: sqlite3.Connection, *, limit: int = 5
) -> list[dict[str, Any]]:
    rows = connection.execute(
        f"""
        {_product_select()}
        ORDER BY p.created_at DESC, p.id DESC
        LIMIT ?
        """,
        (limit,),
    ).fetchall()
    return [dict(row) for row in rows]


def count_image_references(connection: sqlite3.Connection, image_path: str) -> int:
    """Cuenta referencias en productos, categorías y logo de la tienda."""

    products = int(
        connection.execute(
            "SELECT COUNT(*) FROM products WHERE image_path = ?", (image_path,)
        ).fetchone()[0]
    )
    categories = int(
        connection.execute(
            "SELECT COUNT(*) FROM categories WHERE image_path = ?", (image_path,)
        ).fetchone()[0]
    )
    logo = int(
        connection.execute(
            "SELECT COUNT(*) FROM store_settings WHERE logo_path = ?", (image_path,)
        ).fetchone()[0]
    )
    return products + categories + logo
