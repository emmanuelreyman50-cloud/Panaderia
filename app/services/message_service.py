"""Validación y registro de mensajes de contacto."""

from __future__ import annotations

import sqlite3
from typing import Any

from app.errors import AppError
from app.repositories import messages_repo
from app.services import serializers
from app.utils.text import clean_text, normalize_email


def submit_contact_message(
    connection: sqlite3.Connection,
    *,
    name: Any,
    email: Any,
    message: Any,
    honeypot: str = "",
) -> tuple[bool, dict[str, Any] | None]:
    """Guarda un mensaje válido.

    Retorna (guardado, mensaje). Si el honeypot viene diligenciado se simula
    una respuesta exitosa sin almacenar nada, para no dar pistas al bot.
    """

    if isinstance(honeypot, str) and honeypot.strip():
        return False, None

    clean_name = clean_text(
        name,
        field="nombre",
        min_length=2,
        max_length=100,
        error_key="name",
    )
    clean_email = normalize_email(email)
    clean_message = clean_text(
        message,
        field="mensaje",
        min_length=10,
        max_length=2000,
        allow_newlines=True,
        error_key="message",
    )
    if "<script" in clean_message.lower():
        raise AppError(
            422,
            "El mensaje contiene contenido no permitido.",
            code="invalid_content",
        )

    saved = messages_repo.create_message(
        connection,
        name=clean_name,
        email=clean_email,
        message=clean_message,
    )
    connection.commit()
    return True, serializers.message_to_admin(saved)


def list_messages(
    connection: sqlite3.Connection, *, page: int, page_size: int
) -> dict[str, Any]:
    result = messages_repo.list_messages(
        connection, page=page, page_size=page_size
    )
    result["items"] = [
        serializers.message_to_admin(item) for item in result["items"]
    ]
    result["has_prev"] = page > 1
    result["has_next"] = page < result["total_pages"]
    return result


def delete_message(connection: sqlite3.Connection, message_id: int) -> None:
    if messages_repo.get_message(connection, message_id) is None:
        raise AppError(404, "El mensaje no existe.", code="not_found")
    messages_repo.delete_message(connection, message_id)
    connection.commit()
