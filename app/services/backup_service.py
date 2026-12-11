"""Creación, validación y restauración de copias de seguridad completas."""

from __future__ import annotations

import json
import logging
import os
import re
import shutil
import sqlite3
import stat
import tempfile
import threading
import zipfile
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from fastapi import UploadFile

from app.config import Settings
from app.db.connection import SCHEMA_VERSION, connect
from app.errors import AppError, ValidationAppError
from app.security.images import detect_image
from app.utils.text import utc_now, utc_now_iso

logger = logging.getLogger(__name__)

BACKUP_PREFIX = "respaldo_"
BACKUP_FORMAT = "tienda-pan-backup"
BACKUP_FORMAT_VERSION = 1
MAX_RESTORE_ENTRIES = 10000
MAX_RESTORE_UNCOMPRESSED = 500 * 1024 * 1024
_NAME_RE = re.compile(r"^respaldo_[A-Za-z0-9_-]+\.zip$")
_REQUIRED_TABLES = {
    "store_settings",
    "admin_users",
    "sessions",
    "categories",
    "products",
    "contact_messages",
}
_backup_lock = threading.RLock()


def _backup_name() -> str:
    stamp = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S_%f")
    return f"{BACKUP_PREFIX}{stamp}.zip"


def _inside_directory(base: Path, candidate: Path) -> bool:
    try:
        candidate.resolve().relative_to(base.resolve())
        return True
    except ValueError:
        return False


def _safe_backup_path(settings: Settings, filename: str) -> Path:
    if not _NAME_RE.match(filename):
        raise ValidationAppError("El nombre del respaldo no es válido.")
    path = (settings.backups_dir / filename).resolve()
    if not _inside_directory(settings.backups_dir, path) or not path.is_file():
        raise AppError(404, "El respaldo no existe.", code="backup_not_found")
    return path


def _snapshot_database(settings: Settings, destination: Path) -> None:
    source = connect(settings)
    try:
        target = sqlite3.connect(destination)
        try:
            source.backup(target)
        finally:
            target.close()
    finally:
        source.close()


def create_backup(settings: Settings) -> dict[str, Any]:
    """Genera un ZIP con la base de datos y todas las imágenes gestionadas."""

    settings.ensure_directories()
    filename = _backup_name()
    target = settings.backups_dir / filename
    temp_zip = settings.backups_dir / (filename + ".tmp")

    with _backup_lock:
        try:
            with tempfile.TemporaryDirectory(prefix="snapshot_") as temp_name:
                temp_dir = Path(temp_name)
                snapshot = temp_dir / "tienda.db"
                _snapshot_database(settings, snapshot)

                manifest = {
                    "format": BACKUP_FORMAT,
                    "format_version": BACKUP_FORMAT_VERSION,
                    "schema_version": SCHEMA_VERSION,
                    "created_at": utc_now_iso(),
                    "app_version": settings.app_version,
                }

                with zipfile.ZipFile(
                    temp_zip, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=6
                ) as archive:
                    archive.writestr(
                        "manifest.json",
                        json.dumps(manifest, ensure_ascii=False, indent=2),
                    )
                    archive.write(snapshot, "database/tienda.db")
                    for subdir in ("productos", "categorias", "logo"):
                        directory = settings.storage_dir / subdir
                        if not directory.exists():
                            continue
                        for item in sorted(directory.iterdir()):
                            if item.is_file() and item.name != ".gitkeep":
                                archive.write(item, f"storage/{subdir}/{item.name}")

            os.replace(temp_zip, target)
        except Exception:
            temp_zip.unlink(missing_ok=True)
            target.unlink(missing_ok=True)
            raise

    stat_info = target.stat()
    return {
        "filename": filename,
        "size": stat_info.st_size,
        "created_at": datetime.fromtimestamp(
            stat_info.st_mtime, tz=timezone.utc
        ).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "download_url": f"/api/admin/backups/{filename}/download",
    }


def list_backups(settings: Settings) -> list[dict[str, Any]]:
    settings.backups_dir.mkdir(parents=True, exist_ok=True)
    result: list[dict[str, Any]] = []
    for path in sorted(settings.backups_dir.glob("respaldo_*.zip"), reverse=True):
        if not path.is_file() or not _NAME_RE.match(path.name):
            continue
        stat_info = path.stat()
        result.append(
            {
                "filename": path.name,
                "size": stat_info.st_size,
                "created_at": datetime.fromtimestamp(
                    stat_info.st_mtime, tz=timezone.utc
                ).strftime("%Y-%m-%dT%H:%M:%SZ"),
                "download_url": f"/api/admin/backups/{path.name}/download",
            }
        )
    return result


def delete_backup(settings: Settings, filename: str) -> None:
    path = _safe_backup_path(settings, filename)
    with _backup_lock:
        path.unlink(missing_ok=True)


def get_backup_path(settings: Settings, filename: str) -> Path:
    return _safe_backup_path(settings, filename)


def _manual_extract(archive: zipfile.ZipFile, destination: Path) -> None:
    infos = archive.infolist()
    if len(infos) > MAX_RESTORE_ENTRIES:
        raise ValidationAppError("El respaldo contiene demasiados archivos.")
    total_size = 0
    for info in infos:
        total_size += int(info.file_size)
        if total_size > MAX_RESTORE_UNCOMPRESSED:
            raise ValidationAppError(
                "El contenido descomprimido del respaldo es demasiado grande."
            )
        name = info.filename.replace("\\", "/")
        if name.startswith("/") or ".." in Path(name).parts:
            raise ValidationAppError("El respaldo contiene rutas no seguras.")
        if stat.S_ISLNK(info.external_attr >> 16):
            raise ValidationAppError("El respaldo contiene enlaces no permitidos.")
        if info.is_dir():
            continue

        allowed = (
            name == "manifest.json"
            or name == "database/tienda.db"
            or (
                name.startswith("storage/productos/")
                or name.startswith("storage/categorias/")
                or name.startswith("storage/logo/")
            )
        )
        if not allowed:
            raise ValidationAppError(
                "El respaldo contiene archivos no reconocidos y no puede restaurarse."
            )

        target = destination / name
        if not _inside_directory(destination, target):
            raise ValidationAppError("El respaldo contiene rutas no seguras.")
        target.parent.mkdir(parents=True, exist_ok=True)
        with archive.open(info, "r") as source, open(target, "wb") as output:
            shutil.copyfileobj(source, output, length=1024 * 1024)


def _validate_manifest(staging: Path) -> dict[str, Any]:
    manifest_path = staging / "manifest.json"
    if not manifest_path.is_file():
        raise ValidationAppError("El respaldo no contiene el manifiesto requerido.")
    try:
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        raise ValidationAppError("El manifiesto del respaldo no es válido.") from None
    if manifest.get("format") != BACKUP_FORMAT:
        raise ValidationAppError("El archivo no corresponde a un respaldo de esta tienda.")
    try:
        version = int(manifest.get("format_version", 0))
    except (TypeError, ValueError):
        version = 0
    if version < 1 or version > BACKUP_FORMAT_VERSION:
        raise ValidationAppError("La versión del respaldo no es compatible.")
    return manifest


def _validate_database_file(
    settings: Settings, staging: Path, manifest: dict[str, Any]
) -> None:
    database_file = staging / "database" / "tienda.db"
    if not database_file.is_file():
        raise ValidationAppError("El respaldo no contiene la base de datos.")
    try:
        connection = sqlite3.connect(str(database_file))
        connection.execute("PRAGMA query_only = ON")
    except sqlite3.Error:
        raise ValidationAppError("No fue posible abrir la base de datos del respaldo.") from None
    try:
        integrity = connection.execute("PRAGMA integrity_check").fetchone()
        if not integrity or integrity[0] != "ok":
            raise ValidationAppError("La base de datos del respaldo está dañada.")
        tables = {
            row[0]
            for row in connection.execute(
                "SELECT name FROM sqlite_master WHERE type = 'table'"
            ).fetchall()
        }
        if not _REQUIRED_TABLES.issubset(tables):
            raise ValidationAppError(
                "El respaldo no contiene una estructura de tienda válida."
            )
        user_version = int(connection.execute("PRAGMA user_version").fetchone()[0])
        if user_version < 1 or user_version > SCHEMA_VERSION:
            raise ValidationAppError(
                "La versión de la base de datos del respaldo no es compatible."
            )
        settings_row = connection.execute(
            "SELECT business_name FROM store_settings WHERE id = 1"
        ).fetchone()
        if settings_row is None:
            raise ValidationAppError(
                "El respaldo no contiene la información general de la tienda."
            )
    finally:
        connection.close()

    # Valida que las imágenes del respaldo sean realmente JPG/PNG.
    for subdir in ("productos", "categorias", "logo"):
        directory = staging / "storage" / subdir
        if not directory.exists():
            continue
        for image in directory.iterdir():
            if not image.is_file() or image.name.startswith("."):
                continue
            if image.suffix.lower() not in {".jpg", ".jpeg", ".png"}:
                raise ValidationAppError(
                    "El respaldo contiene archivos de imagen no permitidos."
                )
            data = image.read_bytes()
            try:
                detect_image(data, max_bytes=settings.max_image_bytes)
            except ValidationAppError:
                raise ValidationAppError(
                    f"La imagen «{image.name}» del respaldo no es válida."
                ) from None


def _apply_staging(settings: Settings, staging: Path) -> None:
    """Reemplaza la base de datos y las carpetas de imágenes de forma recuperable."""

    rollback = Path(tempfile.mkdtemp(prefix=".rollback_restauracion_", dir=settings.base_dir))
    database_target = settings.database_path
    db_backup = rollback / "tienda.db"
    image_targets = {
        subdir: settings.storage_dir / subdir
        for subdir in ("productos", "categorias", "logo")
    }
    moved_dirs: list[str] = []
    database_moved = False

    try:
        if database_target.exists():
            os.replace(database_target, db_backup)
            database_moved = True
        for subdir, target in image_targets.items():
            if target.exists():
                os.replace(target, rollback / subdir)
                moved_dirs.append(subdir)
            target.mkdir(parents=True, exist_ok=True)

        staged_db = staging / "database" / "tienda.db"
        database_target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(staged_db, database_target)

        for subdir, target in image_targets.items():
            source = staging / "storage" / subdir
            if source.exists():
                for item in source.iterdir():
                    if item.is_file():
                        shutil.copy2(item, target / item.name)
            (target / ".gitkeep").touch(exist_ok=True)

        # Verifica la base restaurada antes de declarar el éxito.
        check = connect(settings)
        try:
            result = check.execute("PRAGMA integrity_check").fetchone()
            if not result or result[0] != "ok":
                raise RuntimeError("La base restaurada no supera la verificación.")
        finally:
            check.close()
    except Exception:
        logger.exception("Error al aplicar el respaldo; se intentará revertir")
        for target in image_targets.values():
            if target.exists():
                shutil.rmtree(target, ignore_errors=True)
        if database_target.exists():
            database_target.unlink(missing_ok=True)
        if database_moved and db_backup.exists():
            os.replace(db_backup, database_target)
        for subdir in moved_dirs:
            original = rollback / subdir
            if original.exists():
                os.replace(original, image_targets[subdir])
        shutil.rmtree(rollback, ignore_errors=True)
        raise
    else:
        shutil.rmtree(rollback, ignore_errors=True)


def restore_from_local(settings: Settings, filename: str) -> dict[str, Any]:
    path = _safe_backup_path(settings, filename)
    return _restore_zip(settings, path)


def _restore_zip(settings: Settings, zip_path: Path) -> dict[str, Any]:
    settings.ensure_directories()
    safety_backup: dict[str, Any] | None = None
    with _backup_lock:
        with tempfile.TemporaryDirectory(prefix="restauracion_") as temp_name:
            staging = Path(temp_name)
            try:
                with zipfile.ZipFile(zip_path, "r") as archive:
                    _manual_extract(archive, staging)
            except zipfile.BadZipFile:
                raise ValidationAppError("El archivo seleccionado no es un ZIP válido.") from None

            manifest = _validate_manifest(staging)
            _validate_database_file(settings, staging, manifest)
            safety_backup = create_backup(settings)
            _apply_staging(settings, staging)

    return {
        "message": "La copia de seguridad se restauró correctamente. Inicia sesión nuevamente.",
        "safety_backup": safety_backup["filename"] if safety_backup else None,
        "restored_at": utc_now_iso(),
        "manifest_created_at": manifest.get("created_at"),
    }


async def restore_from_upload(settings: Settings, upload: UploadFile) -> dict[str, Any]:
    if upload is None or not upload.filename:
        raise ValidationAppError("Selecciona un archivo de respaldo ZIP.")
    if not upload.filename.lower().endswith(".zip"):
        raise ValidationAppError("El archivo debe tener extensión .zip.")

    settings.backups_dir.mkdir(parents=True, exist_ok=True)
    temp_path: Path | None = None
    try:
        with tempfile.NamedTemporaryFile(
            prefix="carga_", suffix=".zip", dir=settings.backups_dir, delete=False
        ) as temp_file:
            temp_path = Path(temp_file.name)
            total = 0
            while True:
                chunk = await upload.read(1024 * 1024)
                if not chunk:
                    break
                total += len(chunk)
                if total > settings.max_backup_upload_bytes:
                    raise ValidationAppError(
                        "El archivo de respaldo supera el tamaño máximo permitido."
                    )
                temp_file.write(chunk)
        if total == 0:
            raise ValidationAppError("El archivo de respaldo está vacío.")
        return _restore_zip(settings, temp_path)
    finally:
        if temp_path is not None:
            temp_path.unlink(missing_ok=True)


def backup_size_label(size: int) -> str:
    if size < 1024:
        return f"{size} B"
    if size < 1024 * 1024:
        return f"{size / 1024:.1f} KB"
    return f"{size / (1024 * 1024):.1f} MB"
