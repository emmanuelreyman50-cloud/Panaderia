"""Reglas de autenticación del administrador único y sus sesiones."""

from __future__ import annotations

import secrets
import sqlite3
import time
from typing import Any

from app.config import Settings
from app.errors import AppError, ConflictError, ValidationAppError
from app.repositories import admin_repo, sessions_repo
from app.security import passwords
from app.security.csrf import generate_csrf_token
from app.utils.text import normalize_email


def admin_exists(connection: sqlite3.Connection) -> bool:
    return admin_repo.count_admins(connection) > 0


def initialize_admin(
    connection: sqlite3.Connection,
    *,
    email_value: str,
    password: str,
    password_confirm: str,
) -> str:
    """Crea el administrador inicial y devuelve el código de recuperación visible una vez."""

    if admin_exists(connection):
        raise ConflictError(
            "La cuenta de administrador ya fue configurada.",
            code="already_initialized",
        )
    email = normalize_email(email_value)
    passwords.validate_password(password, field="password")
    if password != password_confirm:
        raise ValidationAppError(
            "Las contraseñas no coinciden.",
            details={"password_confirm": "Las contraseñas deben coincidir."},
        )

    recovery_raw, recovery_display = passwords.generate_recovery_code()
    try:
        admin_repo.create_admin(
            connection,
            email=email,
            password_hash=passwords.hash_secret(password),
            recovery_code_hash=passwords.hash_secret(recovery_raw),
        )
        connection.commit()
    except sqlite3.IntegrityError:
        raise ConflictError(
            "No fue posible crear el administrador. Inténtalo de nuevo.",
            code="already_initialized",
        ) from None
    return recovery_display


def authenticate(
    connection: sqlite3.Connection,
    settings: Settings,
    *,
    email_value: str,
    password: str,
) -> dict[str, Any]:
    email = normalize_email(email_value)
    admin = admin_repo.get_admin_by_email(connection, email)
    if admin is None or not passwords.verify_secret(password, admin["password_hash"]):
        raise AppError(
            401,
            "Correo o contraseña incorrectos.",
            code="invalid_credentials",
        )

    now = int(time.time())
    sessions_repo.delete_expired(connection, now)
    raw_token = secrets.token_urlsafe(32)
    csrf_token = generate_csrf_token()
    sessions_repo.create_session(
        connection,
        token_hash=passwords.hash_token(raw_token),
        csrf_token=csrf_token,
        created_at=now,
        expires_at=now + settings.session_inactivity_seconds,
    )
    return {
        "token": raw_token,
        "csrf_token": csrf_token,
        "max_age": settings.session_inactivity_seconds,
        "admin": {"id": admin["id"], "email": admin["email"]},
    }


def get_authenticated_session(
    connection: sqlite3.Connection,
    settings: Settings,
    raw_token: str | None,
) -> dict[str, Any] | None:
    """Valida una sesión y renueva su ventana de inactividad."""

    if not raw_token:
        return None
    token_hash = passwords.hash_token(raw_token)
    session = sessions_repo.get_by_token_hash(connection, token_hash)
    if session is None:
        return None
    now = int(time.time())
    if int(session["expires_at"]) <= now:
        sessions_repo.delete_session(connection, int(session["id"]))
        connection.commit()
        return None
    admin = admin_repo.get_admin(connection)
    if admin is None:
        sessions_repo.delete_all_sessions(connection)
        connection.commit()
        return None

    new_expiry = now + settings.session_inactivity_seconds
    sessions_repo.touch_session(
        connection,
        int(session["id"]),
        now=now,
        expires_at=new_expiry,
    )
    connection.commit()
    return {
        "session": {**session, "expires_at": new_expiry, "last_activity_at": now},
        "admin": {"id": admin["id"], "email": admin["email"]},
        "max_age": settings.session_inactivity_seconds,
    }


def logout(connection: sqlite3.Connection, raw_token: str | None) -> None:
    if raw_token:
        sessions_repo.delete_by_token_hash(
            connection, passwords.hash_token(raw_token)
        )
        connection.commit()


def reset_password_with_recovery(
    connection: sqlite3.Connection,
    *,
    email_value: str,
    recovery_code: str,
    new_password: str,
    new_password_confirm: str,
) -> None:
    email = normalize_email(email_value)
    admin = admin_repo.get_admin_by_email(connection, email)
    canonical = passwords.normalize_recovery_input(recovery_code)
    generic_error = AppError(
        400,
        "El correo o el código de recuperación no son válidos.",
        code="invalid_recovery",
    )
    if admin is None or bool(admin["recovery_used"]):
        raise generic_error
    if not passwords.verify_secret(canonical, admin["recovery_code_hash"]):
        raise generic_error

    passwords.validate_password(new_password, field="new_password")
    if new_password != new_password_confirm:
        raise ValidationAppError(
            "Las contraseñas no coinciden.",
            details={"new_password_confirm": "Las contraseñas deben coincidir."},
        )

    updated = admin_repo.consume_recovery_code(
        connection,
        int(admin["id"]),
        password_hash=passwords.hash_secret(new_password),
    )
    if not updated:
        raise generic_error
    sessions_repo.delete_all_sessions(connection)
    connection.commit()


def regenerate_recovery_code(
    connection: sqlite3.Connection,
    *,
    admin_id: int,
    current_password: str,
) -> str:
    admin = admin_repo.get_admin(connection)
    if admin is None or int(admin["id"]) != admin_id:
        raise AppError(401, "La sesión ya no es válida.", code="not_authenticated")
    if not passwords.verify_secret(current_password, admin["password_hash"]):
        raise ValidationAppError(
            "La contraseña actual no es correcta.",
            details={"current_password": "Contraseña incorrecta."},
        )
    recovery_raw, recovery_display = passwords.generate_recovery_code()
    admin_repo.update_recovery_code(
        connection,
        admin_id,
        passwords.hash_secret(recovery_raw),
    )
    connection.commit()
    return recovery_display
