"""Serialización pública de registros. Evita exponer datos internos."""

from __future__ import annotations

from typing import Any

from app.utils.text import format_cop, truncate


def media_url(path: str | None) -> str | None:
    if not path:
        return None
    return f"/media/{path.lstrip('/')}"


def category_to_public(
    category: dict[str, Any], *, include_count: bool = True
) -> dict[str, Any]:
    data: dict[str, Any] = {
        "id": category["id"],
        "name": category["name"],
        "slug": category["slug"],
        "description": category.get("description", ""),
        "image_url": media_url(category.get("image_path")),
        "is_active": bool(category.get("is_active", 1)),
    }
    if include_count:
        data["product_count"] = int(category.get("product_count", 0) or 0)
    return data


def product_to_public(product: dict[str, Any]) -> dict[str, Any]:
    return {
        "id": product["id"],
        "name": product["name"],
        "slug": product["slug"],
        "description": product.get("description", ""),
        "short_description": truncate(product.get("description", ""), 130),
        "price_cop": int(product["price_cop"]),
        "price_formatted": format_cop(int(product["price_cop"])),
        "category": {
            "id": product["category_id"],
            "name": product.get("category_name", ""),
            "slug": product.get("category_slug", ""),
        },
        "image_url": media_url(product.get("image_path")),
        "is_available": bool(product.get("is_active", 1)),
        "created_at": product.get("created_at"),
        "updated_at": product.get("updated_at"),
    }


def product_to_admin(product: dict[str, Any]) -> dict[str, Any]:
    data = product_to_public(product)
    data["is_active"] = bool(product.get("is_active", 1))
    data["image_path"] = product.get("image_path")
    return data


def category_to_admin(category: dict[str, Any]) -> dict[str, Any]:
    data = category_to_public(category)
    data["image_path"] = category.get("image_path")
    data["created_at"] = category.get("created_at")
    data["updated_at"] = category.get("updated_at")
    return data


def settings_to_public(settings_row: dict[str, Any]) -> dict[str, Any]:
    return {
        "business_name": settings_row.get("business_name", "Tienda de Pan"),
        "description": settings_row.get("description", ""),
        "phone": settings_row.get("phone", ""),
        "email": settings_row.get("email", ""),
        "address": settings_row.get("address", ""),
        "facebook": settings_row.get("facebook", ""),
        "instagram": settings_row.get("instagram", ""),
        "whatsapp": settings_row.get("whatsapp", ""),
        "logo_url": media_url(settings_row.get("logo_path")),
        "updated_at": settings_row.get("updated_at"),
    }


def message_to_admin(message: dict[str, Any]) -> dict[str, Any]:
    return {
        "id": message["id"],
        "name": message["name"],
        "email": message["email"],
        "message": message["message"],
        "created_at": message["created_at"],
    }
