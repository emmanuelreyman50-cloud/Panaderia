"""Protección CSRF mediante patrón de doble envío."""

from __future__ import annotations

import hmac
import secrets

from app.errors import AppError

CSRF_HEADER = "X-CSRF-Token"


def generate_csrf_token() -> str:
    return secrets.token_urlsafe(32)


def verify_csrf_values(header_value: str | None, cookie_value: str | None) -> None:
    if not header_value or not cookie_value:
        raise AppError(
            403,
            "No se pudo verificar la seguridad de la solicitud. Recarga la página e inténtalo de nuevo.",
            code="csrf_error",
        )
    if not hmac.compare_digest(header_value, cookie_value):
        raise AppError(
            403,
            "La solicitud de seguridad no es válida. Recarga la página e inténtalo de nuevo.",
            code="csrf_error",
        )


def verify_session_csrf(
    header_value: str | None,
    cookie_value: str | None,
    session_value: str | None,
) -> None:
    """Valida el token del formulario, la cookie y la sesión autenticada."""

    verify_csrf_values(header_value, cookie_value)
    if not session_value or not hmac.compare_digest(header_value or "", session_value):
        raise AppError(
            403,
            "El token de seguridad de la sesión no es válido. Inicia sesión nuevamente.",
            code="csrf_error",
        )
