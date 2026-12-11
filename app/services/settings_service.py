"""Reglas de negocio de la información general y el logo."""

from __future__ import annotations

import sqlite3
from typing import Any

from fastapi import UploadFile

from app.config import Settings
from app.errors import ValidationAppError
from app.repositories import products_repo, settings_repo
from app.services import serializers, storage_service
from app.utils.text import (
    clean_text,
    normalize_email,
    validate_optional_url,
)


def get_settings(connection: sqlite3.Connection) -> dict[str, Any]:
    return serializers.settings_to_public(settings_repo.get_settings(connection))


def update_settings(
    connection: sqlite3.Connection,
    *,
    business_name: Any,
    description: Any,
    phone: Any,
    email: Any,
    address: Any,
    facebook: Any,
    instagram: Any,
    whatsapp: Any,
) -> dict[str, Any]:
    clean_name = clean_text(
        business_name,
        field="nombre del negocio",
        min_length=2,
        max_length=120,
        error_key="business_name",
    )
    clean_description = clean_text(
        description,
        field="descripción",
        required=False,
        max_length=2000,
        allow_newlines=True,
        error_key="description",
    )
    clean_phone = clean_text(
        phone,
        field="teléfono",
        required=False,
        max_length=50,
        error_key="phone",
    )
    clean_email = clean_text(
        email,
        field="correo electrónico",
        required=False,
        max_length=254,
        error_key="email",
    )
    if clean_email:
        clean_email = normalize_email(clean_email)
    clean_address = clean_text(
        address,
        field="dirección",
        required=False,
        max_length=250,
        error_key="address",
    )
    facebook = validate_optional_url(
        facebook, field="Facebook", error_key="facebook"
    )
    instagram = validate_optional_url(
        instagram, field="Instagram", error_key="instagram"
    )
    whatsapp = validate_optional_url(
        whatsapp, field="WhatsApp", error_key="whatsapp"
    )

    row = settings_repo.update_settings(
        connection,
        business_name=clean_name,
        description=clean_description,
        phone=clean_phone,
        email=clean_email,
        address=clean_address,
        facebook=facebook,
        instagram=instagram,
        whatsapp=whatsapp,
    )
    connection.commit()
    return serializers.settings_to_public(row)


async def update_logo(
    connection: sqlite3.Connection,
    settings: Settings,
    logo: UploadFile | None,
) -> dict[str, Any]:
    new_logo = await storage_service.save_image(
        logo, settings=settings, subdir="logo", prefix="logo"
    )
    if not new_logo:
        raise ValidationAppError("Selecciona una imagen JPG, JPEG o PNG para el logo.")
    current = settings_repo.get_settings(connection)
    old_logo = current.get("logo_path")
    try:
        row = settings_repo.set_logo(connection, new_logo)
        connection.commit()
    except Exception:
        connection.rollback()
        storage_service.remove_image(settings, new_logo)
        raise
    if old_logo:
        storage_service.remove_image(settings, old_logo, connection=connection)
    return serializers.settings_to_public(row)


def delete_logo(connection: sqlite3.Connection, settings: Settings) -> dict[str, Any]:
    current = settings_repo.get_settings(connection)
    old_logo = current.get("logo_path")
    row = settings_repo.set_logo(connection, None)
    connection.commit()
    if old_logo:
        storage_service.remove_image(settings, old_logo, connection=connection)
    return serializers.settings_to_public(row)
