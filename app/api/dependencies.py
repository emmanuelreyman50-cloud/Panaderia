"""Dependencias comunes de FastAPI."""

from __future__ import annotations

import hashlib
import sqlite3
from typing import Any, Iterator

from fastapi import Depends, Request, Response

from app.config import Settings
from app.db.connection import database
from app.errors import AppError
from app.security.csrf import CSRF_HEADER, verify_csrf_values, verify_session_csrf
from app.services import auth_service


def get_settings(request: Request) -> Settings:
    return request.app.state.settings


def get_db(
    request: Request,
    settings: Settings = Depends(get_settings),
) -> Iterator[sqlite3.Connection]:
    with database(settings) as connection:
        yield connection


def _refresh_cookies(
    response: Response,
    settings: Settings,
    *,
    raw_token: str,
    csrf_token: str,
    max_age: int,
) -> None:
    response.set_cookie(
        key=settings.session_cookie_name,
        value=raw_token,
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


def require_admin(
    request: Request,
    response: Response,
    connection: sqlite3.Connection = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> dict[str, Any]:
    raw_token = request.cookies.get(settings.session_cookie_name)
    authenticated = auth_service.get_authenticated_session(
        connection, settings, raw_token
    )
    if authenticated is None:
        response.delete_cookie(settings.session_cookie_name, path="/")
        raise AppError(
            401,
            "Tu sesión no es válida o ha expirado. Inicia sesión nuevamente.",
            code="not_authenticated",
        )
    _refresh_cookies(
        response,
        settings,
        raw_token=raw_token or "",
        csrf_token=authenticated["session"]["csrf_token"],
        max_age=int(authenticated["max_age"]),
    )
    request.state.admin = authenticated["admin"]
    return authenticated


def verify_csrf(
    request: Request,
    authenticated: dict[str, Any] = Depends(require_admin),
) -> None:
    verify_session_csrf(
        request.headers.get(CSRF_HEADER),
        request.cookies.get(request.app.state.settings.csrf_cookie_name),
        authenticated["session"]["csrf_token"],
    )


def verify_public_csrf(request: Request) -> None:
    verify_csrf_values(
        request.headers.get(CSRF_HEADER),
        request.cookies.get(request.app.state.settings.csrf_cookie_name),
    )


def require_admin_standalone(
    request: Request,
    response: Response,
    settings: Settings = Depends(get_settings),
) -> dict[str, Any]:
    """Valida la sesión sin mantener abierta una conexión a SQLite.

    Se usa en las rutas de respaldo, ya que la restauración reemplaza el
    archivo de base de datos y no debe tener conexiones abiertas.
    """

    raw_token = request.cookies.get(settings.session_cookie_name)
    with database(settings) as connection:
        authenticated = auth_service.get_authenticated_session(
            connection, settings, raw_token
        )
    if authenticated is None:
        raise AppError(
            401,
            "Tu sesión no es válida o ha expirado. Inicia sesión nuevamente.",
            code="not_authenticated",
        )
    _refresh_cookies(
        response,
        settings,
        raw_token=raw_token or "",
        csrf_token=authenticated["session"]["csrf_token"],
        max_age=int(authenticated["max_age"]),
    )
    request.state.admin = authenticated["admin"]
    return authenticated


def require_admin_csrf_standalone(
    request: Request,
    authenticated: dict[str, Any] = Depends(require_admin_standalone),
) -> dict[str, Any]:
    verify_session_csrf(
        request.headers.get(CSRF_HEADER),
        request.cookies.get(request.app.state.settings.csrf_cookie_name),
        authenticated["session"]["csrf_token"],
    )
    return authenticated


def client_key(request: Request) -> str:
    host = request.client.host if request.client else "desconocido"
    return hashlib.sha256(host.encode("utf-8")).hexdigest()[:32]
