"""Rutas de configuración inicial, sesión y recuperación del administrador."""

from __future__ import annotations

import sqlite3
from typing import Any

from fastapi import APIRouter, Depends, Request, Response

from app.api.dependencies import (
    get_db,
    get_settings,
    require_admin,
    verify_csrf,
    verify_public_csrf,
)
from app.config import Settings
from app.errors import AppError
from app.security.csrf import generate_csrf_token
from app.schemas.auth import (
    AdminSetupRequest,
    LoginRequest,
    RecoveryCodeRegenerateRequest,
    RecoveryResetRequest,
)
from app.services import auth_service


router = APIRouter(tags=["Autenticación"])
admin_router = APIRouter(prefix="/api/admin", tags=["Autenticación"])


def ok(data: Any) -> dict[str, Any]:
    return {"ok": True, "data": data}


def _set_auth_cookies(
    response: Response,
    settings: Settings,
    *,
    token: str,
    csrf_token: str,
    max_age: int,
) -> None:
    response.set_cookie(
        key=settings.session_cookie_name,
        value=token,
        max_age=max_age,
        httponly=True,
        secure=settings.session_cookie_secure,
        samesite="lax",
        path="/",
    )
    response.set_cookie(
        key=settings.csrf_cookie_name,
        value=csrf_token,
        max_age=max_age,
        httponly=False,
        secure=settings.session_cookie_secure,
        samesite="lax",
        path="/",
    )


def _clear_auth_cookies(response: Response, settings: Settings) -> None:
    response.delete_cookie(
        settings.session_cookie_name,
        path="/",
        secure=settings.session_cookie_secure,
        samesite="lax",
    )
    response.delete_cookie(
        settings.csrf_cookie_name,
        path="/",
        secure=settings.session_cookie_secure,
        samesite="lax",
    )


@router.get("/api/auth/csrf")
def csrf_token(
    request: Request,
    response: Response,
    settings: Settings = Depends(get_settings),
) -> dict[str, Any]:
    token = request.cookies.get(settings.csrf_cookie_name)
    if not token or len(token) < 20:
        token = generate_csrf_token()
    response.set_cookie(
        key=settings.csrf_cookie_name,
        value=token,
        max_age=settings.session_inactivity_seconds,
        httponly=False,
        secure=settings.session_cookie_secure,
        samesite="lax",
        path="/",
    )
    response.headers["Cache-Control"] = "no-store"
    return ok({"csrf_token": token})


@admin_router.get("/setup-status")
def setup_status(connection: sqlite3.Connection = Depends(get_db)) -> dict[str, Any]:
    return ok({"initialized": auth_service.admin_exists(connection)})


@admin_router.post("/setup", status_code=201)
def setup(
    payload: AdminSetupRequest,
    connection: sqlite3.Connection = Depends(get_db),
    _csrf: None = Depends(verify_public_csrf),
) -> dict[str, Any]:
    recovery_code = auth_service.initialize_admin(
        connection,
        email_value=payload.email,
        password=payload.password,
        password_confirm=payload.password_confirm,
    )
    return ok(
        {
            "message": "Administrador configurado correctamente.",
            "recovery_code": recovery_code,
            "warning": "Guarda este código. No volverá a mostrarse y será necesario para recuperar la contraseña.",
        }
    )


@admin_router.post("/login")
def login(
    payload: LoginRequest,
    response: Response,
    settings: Settings = Depends(get_settings),
    connection: sqlite3.Connection = Depends(get_db),
    _csrf: None = Depends(verify_public_csrf),
) -> dict[str, Any]:
    if not auth_service.admin_exists(connection):
        raise AppError(
            409,
            "La tienda aún no tiene un administrador configurado.",
            code="setup_required",
        )
    parsed = payload
    authenticated = auth_service.authenticate(
        connection,
        settings,
        email_value=parsed.email,
        password=parsed.password,
    )
    _set_auth_cookies(
        response,
        settings,
        token=authenticated["token"],
        csrf_token=authenticated["csrf_token"],
        max_age=int(authenticated["max_age"]),
    )
    response.headers["Cache-Control"] = "no-store"
    return ok({"admin": authenticated["admin"], "message": "Sesión iniciada."})


@admin_router.post("/logout")
def logout(
    request: Request,
    response: Response,
    settings: Settings = Depends(get_settings),
    connection: sqlite3.Connection = Depends(get_db),
    authenticated: dict[str, Any] = Depends(require_admin),
    _csrf: None = Depends(verify_csrf),
) -> dict[str, Any]:
    auth_service.logout(
        connection, request.cookies.get(settings.session_cookie_name)
    )
    _clear_auth_cookies(response, settings)
    response.headers["Cache-Control"] = "no-store"
    return ok({"message": "Sesión cerrada."})


@admin_router.get("/session")
def session_info(
    authenticated: dict[str, Any] = Depends(require_admin),
) -> dict[str, Any]:
    return ok(
        {
            "admin": authenticated["admin"],
            "csrf_token": authenticated["session"]["csrf_token"],
            "expires_in": int(authenticated["max_age"]),
        }
    )


@admin_router.post("/recover")
def recover_password(
    payload: RecoveryResetRequest,
    connection: sqlite3.Connection = Depends(get_db),
    _csrf: None = Depends(verify_public_csrf),
) -> dict[str, Any]:
    parsed = payload
    auth_service.reset_password_with_recovery(
        connection,
        email_value=parsed.email,
        recovery_code=parsed.recovery_code,
        new_password=parsed.new_password,
        new_password_confirm=parsed.new_password_confirm,
    )
    return ok({"message": "Contraseña actualizada. Ya puedes iniciar sesión."})


@admin_router.post("/recovery-code")
def new_recovery_code(
    payload: RecoveryCodeRegenerateRequest,
    connection: sqlite3.Connection = Depends(get_db),
    authenticated: dict[str, Any] = Depends(require_admin),
    _csrf: None = Depends(verify_csrf),
) -> dict[str, Any]:
    parsed = payload
    code = auth_service.regenerate_recovery_code(
        connection,
        admin_id=int(authenticated["admin"]["id"]),
        current_password=parsed.current_password,
    )
    return ok(
        {
            "recovery_code": code,
            "warning": "El código anterior quedó invalidado. Guarda este nuevo código.",
        }
    )
