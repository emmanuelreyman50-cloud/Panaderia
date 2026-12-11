"""Rutas administrativas de copias de seguridad y restauración."""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Depends, File, UploadFile
from fastapi.responses import FileResponse
from starlette.concurrency import run_in_threadpool

from app.api.dependencies import (
    get_settings,
    require_admin_csrf_standalone,
    require_admin_standalone,
)
from app.config import Settings
from app.services import backup_service


router = APIRouter(
    prefix="/api/admin/backups",
    tags=["Copias de seguridad"],
    dependencies=[Depends(require_admin_standalone)],
)


def ok(data: Any) -> dict[str, Any]:
    return {"ok": True, "data": data}


@router.get("")
def list_backups(settings: Settings = Depends(get_settings)) -> dict[str, Any]:
    return ok({"items": backup_service.list_backups(settings)})


@router.post("", dependencies=[Depends(require_admin_csrf_standalone)], status_code=201)
def create_backup(settings: Settings = Depends(get_settings)) -> dict[str, Any]:
    backup = backup_service.create_backup(settings)
    return ok(backup)


@router.get("/{filename}/download")
def download_backup(
    filename: str,
    settings: Settings = Depends(get_settings),
) -> FileResponse:
    path = backup_service.get_backup_path(settings, filename)
    return FileResponse(
        path,
        media_type="application/zip",
        filename=filename,
    )


@router.post("/{filename}/restore", dependencies=[Depends(require_admin_csrf_standalone)])
async def restore_backup(
    filename: str,
    settings: Settings = Depends(get_settings),
) -> dict[str, Any]:
    result = await run_in_threadpool(
        backup_service.restore_from_local, settings, filename
    )
    return ok(result)


@router.post("/restore-upload", dependencies=[Depends(require_admin_csrf_standalone)])
async def restore_uploaded_backup(
    file: UploadFile | None = File(None),
    settings: Settings = Depends(get_settings),
) -> dict[str, Any]:
    if file is None:
        from app.errors import ValidationAppError

        raise ValidationAppError("Selecciona un archivo de respaldo ZIP.")
    result = await backup_service.restore_from_upload(settings, file)
    return ok(result)


@router.delete("/{filename}", dependencies=[Depends(require_admin_csrf_standalone)])
def delete_backup(
    filename: str,
    settings: Settings = Depends(get_settings),
) -> dict[str, Any]:
    backup_service.delete_backup(settings, filename)
    return ok({"message": "Respaldo eliminado."})
