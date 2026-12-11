"""Reglas de negocio de productos."""

from __future__ import annotations

import sqlite3
from typing import Any

from fastapi import UploadFile

from app.config import Settings
from app.errors import NotFoundError, ValidationAppError
from app.repositories import categories_repo, products_repo
from app.services import serializers, storage_service
from app.utils.text import clean_text, slugify, validate_price


def _unique_slug(
    connection: sqlite3.Connection,
    name: str,
    *,
    exclude_id: int | None = None,
) -> str:
    base = slugify(name)
    candidate = base
    suffix = 2
    while products_repo.slug_exists(connection, candidate, exclude_id=exclude_id):
        candidate = f"{base[:72]}-{suffix}"
        suffix += 1
        if suffix > 999:
            raise ValidationAppError("No fue posible generar una URL única para el producto.")
    return candidate


def validate_product_fields(
    connection: sqlite3.Connection,
    *,
    name: Any,
    description: Any,
    price: Any,
    category_id: Any,
) -> tuple[str, str, int, int]:
    clean_name = clean_text(
        name,
        field="nombre",
        min_length=2,
        max_length=120,
        error_key="name",
    )
    clean_description = clean_text(
        description,
        field="descripción",
        min_length=10,
        max_length=3000,
        allow_newlines=True,
        error_key="description",
    )
    clean_price = validate_price(price)
    try:
        parsed_category_id = int(category_id)
    except (TypeError, ValueError):
        raise ValidationAppError(
            "Selecciona una categoría válida.",
            details={"category_id": "Categoría no válida."},
        ) from None
    category = categories_repo.get_category_by_id(connection, parsed_category_id)
    if category is None:
        raise ValidationAppError(
            "La categoría seleccionada no existe.",
            details={"category_id": "Categoría no válida."},
        )
    return clean_name, clean_description, clean_price, parsed_category_id


async def create_product(
    connection: sqlite3.Connection,
    settings: Settings,
    *,
    name: Any,
    description: Any,
    price: Any,
    category_id: Any,
    is_active: bool,
    image: UploadFile | None,
) -> dict[str, Any]:
    clean_name, clean_description, clean_price, parsed_category_id = (
        validate_product_fields(
            connection,
            name=name,
            description=description,
            price=price,
            category_id=category_id,
        )
    )
    image_path = await storage_service.save_image(
        image, settings=settings, subdir="productos", prefix="producto"
    )
    try:
        product = products_repo.create_product(
            connection,
            name=clean_name,
            slug=_unique_slug(connection, clean_name),
            description=clean_description,
            price_cop=clean_price,
            category_id=parsed_category_id,
            image_path=image_path,
            is_active=is_active,
        )
        connection.commit()
    except Exception:
        connection.rollback()
        if image_path:
            storage_service.remove_image(settings, image_path)
        raise
    return serializers.product_to_admin(product)


async def update_product(
    connection: sqlite3.Connection,
    settings: Settings,
    product_id: int,
    *,
    name: Any,
    description: Any,
    price: Any,
    category_id: Any,
    is_active: bool,
    image: UploadFile | None,
    remove_image: bool,
) -> dict[str, Any]:
    existing = products_repo.get_product_by_id(connection, product_id)
    if existing is None:
        raise NotFoundError("El producto no existe.")

    clean_name, clean_description, clean_price, parsed_category_id = (
        validate_product_fields(
            connection,
            name=name,
            description=description,
            price=price,
            category_id=category_id,
        )
    )
    new_image = await storage_service.save_image(
        image, settings=settings, subdir="productos", prefix="producto"
    )
    old_image = existing.get("image_path")
    final_image = new_image if new_image else (None if remove_image else old_image)

    try:
        product = products_repo.update_product(
            connection,
            product_id,
            name=clean_name,
            slug=_unique_slug(connection, clean_name, exclude_id=product_id),
            description=clean_description,
            price_cop=clean_price,
            category_id=parsed_category_id,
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
    assert product is not None
    return serializers.product_to_admin(product)


def toggle_product_status(
    connection: sqlite3.Connection, product_id: int, is_active: bool
) -> dict[str, Any]:
    product = products_repo.update_product_status(connection, product_id, is_active)
    if product is None:
        raise NotFoundError("El producto no existe.")
    connection.commit()
    return serializers.product_to_admin(product)


def delete_product(connection: sqlite3.Connection, settings: Settings, product_id: int) -> None:
    existing = products_repo.get_product_by_id(connection, product_id)
    if existing is None:
        raise NotFoundError("El producto no existe.")
    image_path = existing.get("image_path")
    products_repo.delete_product(connection, product_id)
    connection.commit()
    if image_path:
        storage_service.remove_image(settings, image_path, connection=connection)


async def set_product_image(
    connection: sqlite3.Connection,
    settings: Settings,
    product_id: int,
    image: UploadFile | None,
) -> dict[str, Any]:
    existing = products_repo.get_product_by_id(connection, product_id)
    if existing is None:
        raise NotFoundError("El producto no existe.")
    new_image = await storage_service.save_image(
        image, settings=settings, subdir="productos", prefix="producto"
    )
    if not new_image:
        raise ValidationAppError("Selecciona una imagen JPG, JPEG o PNG.")
    old_image = existing.get("image_path")
    try:
        product = products_repo.update_product_image(connection, product_id, new_image)
        connection.commit()
    except Exception:
        connection.rollback()
        storage_service.remove_image(settings, new_image)
        raise
    if old_image:
        storage_service.remove_image(settings, old_image, connection=connection)
    assert product is not None
    return serializers.product_to_admin(product)


def delete_product_image(
    connection: sqlite3.Connection, settings: Settings, product_id: int
) -> dict[str, Any]:
    existing = products_repo.get_product_by_id(connection, product_id)
    if existing is None:
        raise NotFoundError("El producto no existe.")
    old_image = existing.get("image_path")
    product = products_repo.update_product_image(connection, product_id, None)
    connection.commit()
    if old_image:
        storage_service.remove_image(settings, old_image, connection=connection)
    assert product is not None
    return serializers.product_to_admin(product)


def list_public_products(
    connection: sqlite3.Connection,
    *,
    page: int,
    page_size: int,
    search: str,
    category_slug: str,
) -> dict[str, Any]:
    result = products_repo.list_public_products(
        connection,
        page=page,
        page_size=page_size,
        search=search,
        category_slug=category_slug,
    )
    result["items"] = [
        serializers.product_to_public(item) for item in result["items"]
    ]
    result["has_prev"] = page > 1
    result["has_next"] = page < result["total_pages"]
    return result


def list_admin_products(
    connection: sqlite3.Connection,
    *,
    page: int,
    page_size: int,
    search: str,
    category_id: int | None,
    status: str,
) -> dict[str, Any]:
    result = products_repo.list_admin_products(
        connection,
        page=page,
        page_size=page_size,
        search=search,
        category_id=category_id,
        status=status,
    )
    result["items"] = [
        serializers.product_to_admin(item) for item in result["items"]
    ]
    result["has_prev"] = page > 1
    result["has_next"] = page < result["total_pages"]
    return result


def get_product_public(connection: sqlite3.Connection, slug: str) -> dict[str, Any]:
    product = products_repo.get_product_by_slug(connection, slug)
    if product is None:
        raise NotFoundError("El producto no existe o ya no está disponible.")
    result = serializers.product_to_public(product)
    related = products_repo.related_products(
        connection,
        product_id=int(product["id"]),
        category_id=int(product["category_id"]),
        limit=4,
    )
    result["related"] = [serializers.product_to_public(item) for item in related]
    return result


def get_featured_products(
    connection: sqlite3.Connection, *, limit: int = 8
) -> list[dict[str, Any]]:
    return [
        serializers.product_to_public(item)
        for item in products_repo.featured_products(connection, limit=limit)
    ]
