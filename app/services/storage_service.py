"""Guardado y eliminación segura de archivos de imagen locales."""

from __future__ import annotations

import logging
import os
import uuid
from pathlib import Path

from fastapi import UploadFile

from app.config import Settings
from app.errors import ValidationAppError
from app.repositories import products_repo
from app.security.images import detect_image

logger = logging.getLogger(__name__)

_ALLOWED_PREFIXES = ("productos/", "categorias/", "logo/")


async def save_image(
    upload: UploadFile | None,
    *,
    settings: Settings,
    subdir: str,
    prefix: str,
) -> str | None:
    """Valida y guarda una imagen. Retorna la ruta relativa o None."""

    if upload is None or not upload.filename:
        return None
    if subdir not in {"productos", "categorias", "logo"}:
        raise RuntimeError("Carpeta de imágenes no permitida.")

    data = await upload.read(settings.max_image_bytes + 1)
    if len(data) > settings.max_image_bytes:
        limit_mb = settings.max_image_bytes // (1024 * 1024)
        raise ValidationAppError(
            f"La imagen supera el tamaño máximo permitido de {limit_mb} MB."
        )
    extension, _mime = detect_image(data, max_bytes=settings.max_image_bytes)

    filename = f"{prefix}_{uuid.uuid4().hex}.{extension}"
    relative_path = f"{subdir}/{filename}"
    target = settings.storage_dir / relative_path
    target.parent.mkdir(parents=True, exist_ok=True)
    temp_path = target.with_name(target.name + ".tmp")

    try:
        temp_path.write_bytes(data)
        os.replace(temp_path, target)
    finally:
        if temp_path.exists():
            try:
                temp_path.unlink()
            except OSError:
                logger.warning("No se pudo eliminar el archivo temporal %s", temp_path)

    return relative_path


def remove_image(
    settings: Settings,
    relative_path: str | None,
    *,
    connection=None,
) -> bool:
    """Elimina una imagen si pertenece a una carpeta permitida y no está en uso."""

    if not relative_path:
        return False
    if not relative_path.startswith(_ALLOWED_PREFIXES):
        logger.warning("Se rechazó la eliminación de una ruta no permitida: %s", relative_path)
        return False

    if connection is not None and products_repo.count_image_references(
        connection, relative_path
    ) > 0:
        return False

    path = (settings.storage_dir / relative_path).resolve()
    storage_root = settings.storage_dir.resolve()
    try:
        path.relative_to(storage_root)
    except ValueError:
        logger.warning("Ruta fuera del almacenamiento: %s", relative_path)
        return False

    if not path.exists() or not path.is_file():
        return False

    try:
        path.unlink()
        return True
    except OSError:
        logger.warning("No se pudo eliminar la imagen %s", path, exc_info=True)
        return False


def absolute_media_path(settings: Settings, relative_path: str | None) -> Path | None:
    if not relative_path:
        return None
    path = (settings.storage_dir / relative_path).resolve()
    try:
        path.relative_to(settings.storage_dir.resolve())
    except ValueError:
        return None
    return path if path.is_file() else None
