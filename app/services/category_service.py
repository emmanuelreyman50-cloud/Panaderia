"""Reglas de negocio de categorías."""

from __future__ import annotations

import sqlite3
import unicodedata
from typing import Any

from fastapi import UploadFile

from app.config import Settings
from app.errors import ConflictError, NotFoundError, ValidationAppError
from app.repositories import categories_repo
from app.services import serializers, storage_service
from app.utils.text import clean_text, slugify


def _unique_slug(
    connection: sqlite3.Connection,
    name: str,
    *,
    exclude_id: int | None = None,
) -> str:
    base = slugify(name)
    candidate = base
    suffix = 2
    while categories_repo.slug_exists(connection, candidate, exclude_id=exclude_id):
        candidate = f"{base[:72]}-{suffix}"
        suffix += 1
        if suffix > 999:
            raise ValidationAppError("No fue posible generar una URL única para la categoría.")
    return candidate


def _validate_fields(
    connection: sqlite3.Connection,
    *,
    name: Any,
    description: Any,
    category_id: int | None = None,
) -> tuple[str, str]:
    clean_name = clean_text(
        name,
        field="nombre",
        min_length=2,
        max_length=80,
        error_key="name",
    )
    clean_description = clean_text(
        description,
        field="descripción",
        required=False,
        max_length=500,
        allow_newlines=True,
        error_key="description",
    )
    if categories_repo.name_exists(connection, clean_name, exclude_id=category_id):
        raise ConflictError(
            "Ya existe una categoría con ese nombre.",
            code="category_name_taken",
            details={"name": "Ya existe una categoría con este nombre."},
        )
    return clean_name, clean_description


async def create_category(
    connection: sqlite3.Connection,
    settings: Settings,
    *,
    name: Any,
    description: Any,
    is_active: bool,
    image: UploadFile | None,
) -> dict[str, Any]:
    clean_name, clean_description = _validate_fields(
        connection, name=name, description=description
    )
    image_path = await storage_service.save_image(
        image, settings=settings, subdir="categorias", prefix="categoria"
    )
    try:
        category = categories_repo.create_category(
            connection,
            name=clean_name,
            slug=_unique_slug(connection, clean_name),
            description=clean_description,
            image_path=image_path,
            is_active=is_active,
        )
        connection.commit()
    except Exception:
        connection.rollback()
        if image_path:
            storage_service.remove_image(settings, image_path)
        raise
    return serializers.category_to_admin(category)


async def update_category(
    connection: sqlite3.Connection,
    settings: Settings,
    category_id: int,
    *,
    name: Any,
    description: Any,
    is_active: bool,
    image: UploadFile | None,
    remove_image: bool,
) -> dict[str, Any]:
    existing = categories_repo.get_category_by_id(connection, category_id)
    if existing is None:
        raise NotFoundError("La categoría no existe.")

    clean_name, clean_description = _validate_fields(
        connection,
        name=name,
        description=description,
        category_id=category_id,
    )
    new_image = await storage_service.save_image(
        image, settings=settings, subdir="categorias", prefix="categoria"
    )
    old_image = existing.get("image_path")
    final_image = new_image if new_image else (None if remove_image else old_image)

    try:
        category = categories_repo.update_category(
            connection,
            category_id,
            name=clean_name,
            slug=_unique_slug(connection, clean_name, exclude_id=category_id),
            description=clean_description,
            image_path=final_image,
            is_active=is_active,
        )
        connection.commit()
    except Exception:
        connection.rollback()
        if new_image:
            storage_service.remove_image(settings, new_image)
        raise

    if old_image and old_image != final_image:
        storage_service.remove_image(settings, old_image, connection=connection)
    assert category is not None
    return serializers.category_to_admin(category)


def toggle_category_status(
    connection: sqlite3.Connection, category_id: int, is_active: bool
) -> dict[str, Any]:
    existing = categories_repo.get_category_by_id(connection, category_id)
    if existing is None:
        raise NotFoundError("La categoría no existe.")
    category = categories_repo.update_category_status(connection, category_id, is_active)
    connection.commit()
    assert category is not None
    return serializers.category_to_admin(category)


def delete_category(connection: sqlite3.Connection, settings: Settings, category_id: int) -> None:
    existing = categories_repo.get_category_by_id(connection, category_id)
    if existing is None:
        raise NotFoundError("La categoría no existe.")
    product_count = categories_repo.count_products(connection, category_id)
    if product_count > 0:
        raise ConflictError(
            "No se puede eliminar la categoría porque tiene productos asociados. "
            "Reasigna o elimina esos productos primero.",
            code="category_in_use",
        )

    image_path = existing.get("image_path")
    categories_repo.delete_category(connection, category_id)
    connection.commit()
    if image_path:
        storage_service.remove_image(settings, image_path, connection=connection)


async def set_category_image(
    connection: sqlite3.Connection,
    settings: Settings,
    category_id: int,
    image: UploadFile | None,
) -> dict[str, Any]:
    existing = categories_repo.get_category_by_id(connection, category_id)
    if existing is None:
        raise NotFoundError("La categoría no existe.")
    new_image = await storage_service.save_image(
        image, settings=settings, subdir="categorias", prefix="categoria"
    )
    if not new_image:
        raise ValidationAppError("Selecciona una imagen JPG, JPEG o PNG.")
    old_image = existing.get("image_path")
    try:
        category = categories_repo.update_category_image(
            connection, category_id, new_image
        )
        connection.commit()
    except Exception:
        connection.rollback()
        storage_service.remove_image(settings, new_image)
        raise
    if old_image:
        storage_service.remove_image(settings, old_image, connection=connection)
    assert category is not None
    return serializers.category_to_admin(category)


def delete_category_image(
    connection: sqlite3.Connection, settings: Settings, category_id: int
) -> dict[str, Any]:
    existing = categories_repo.get_category_by_id(connection, category_id)
    if existing is None:
        raise NotFoundError("La categoría no existe.")
    old_image = existing.get("image_path")
    category = categories_repo.update_category_image(connection, category_id, None)
    connection.commit()
    if old_image:
        storage_service.remove_image(settings, old_image, connection=connection)
    assert category is not None
    return serializers.category_to_admin(category)


def get_categories_public(connection: sqlite3.Connection) -> list[dict[str, Any]]:
    return [
        serializers.category_to_public(item)
        for item in categories_repo.list_categories(connection, active_only=True)
    ]


def get_categories_admin(connection: sqlite3.Connection) -> list[dict[str, Any]]:
    return [
        serializers.category_to_admin(item)
        for item in categories_repo.list_categories(connection)
    ]
