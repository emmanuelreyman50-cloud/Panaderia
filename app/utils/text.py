"""Validación y normalización de textos usados por la tienda."""

from __future__ import annotations

import re
import unicodedata
import uuid
from datetime import datetime, timezone
from typing import Any

from app.errors import ValidationAppError

_EMAIL_RE = re.compile(
    r"^[A-Za-z0-9.!#$%&'*+/=?^_`{|}~-]+@"
    r"[A-Za-z0-9](?:[A-Za-z0-9-]{0,61}[A-Za-z0-9])?"
    r"(?:\.[A-Za-z0-9](?:[A-Za-z0-9-]{0,61}[A-Za-z0-9])?)+$"
)
_URL_RE = re.compile(r"^https?://[^\s<>\"']{3,}$", re.IGNORECASE)
_CONTROL_RE = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]")


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


def utc_now_iso() -> str:
    return utc_now().strftime("%Y-%m-%dT%H:%M:%SZ")


def slugify(value: str) -> str:
    """Convierte un nombre en un slug ASCII legible y estable."""

    normalized = unicodedata.normalize("NFKD", value)
    ascii_value = normalized.encode("ascii", "ignore").decode("ascii").lower()
    ascii_value = re.sub(r"[^a-z0-9]+", "-", ascii_value).strip("-")
    return ascii_value[:80].strip("-") or f"producto-{uuid.uuid4().hex[:8]}"


def clean_text(
    value: Any,
    *,
    field: str,
    min_length: int = 0,
    max_length: int = 500,
    required: bool = True,
    allow_newlines: bool = False,
    error_key: str | None = None,
) -> str:
    """Limpia un texto, rechaza controles y valida longitud.

    ``error_key`` permite que el detalle del error use el nombre del campo del
    formulario (por ejemplo ``name``) aunque el mensaje sea en español.
    """

    key = error_key or field
    if value is None:
        value = ""
    if not isinstance(value, str):
        value = str(value)
    value = value.replace("\r\n", "\n").replace("\r", "\n")
    value = _CONTROL_RE.sub("", value)
    if not allow_newlines:
        value = value.replace("\n", " ")
    value = re.sub(r"[ \t]+", " ", value).strip()
    if required and not value:
        raise ValidationAppError(
            f"El campo «{field}» es obligatorio.",
            details={key: "Este campo es obligatorio."},
        )
    if value and len(value) < min_length:
        raise ValidationAppError(
            f"El campo «{field}» debe tener al menos {min_length} caracteres.",
            details={key: f"Mínimo {min_length} caracteres."},
        )
    if len(value) > max_length:
        raise ValidationAppError(
            f"El campo «{field}» no puede superar {max_length} caracteres.",
            details={key: f"Máximo {max_length} caracteres."},
        )
    return value


def normalize_email(value: Any) -> str:
    email = clean_text(
        value,
        field="correo electrónico",
        min_length=5,
        max_length=254,
        error_key="email",
    ).lower()
    if not _EMAIL_RE.match(email):
        raise ValidationAppError(
            "Ingresa un correo electrónico válido.",
            details={"email": "Formato de correo no válido."},
        )
    return email


def validate_optional_url(
    value: Any, *, field: str, error_key: str | None = None
) -> str:
    key = error_key or field
    url = clean_text(
        value,
        field=field,
        required=False,
        max_length=300,
        error_key=key,
    )
    if url and not _URL_RE.match(url):
        raise ValidationAppError(
            f"El campo «{field}» debe iniciar con http:// o https://.",
            details={key: "URL no válida."},
        )
    return url


def validate_price(value: Any) -> int:
    try:
        price = int(value)
    except (TypeError, ValueError):
        raise ValidationAppError(
            "El precio debe ser un número entero en pesos colombianos.",
            details={"price": "Precio no válido."},
        ) from None
    if price < 0:
        raise ValidationAppError(
            "El precio no puede ser negativo.",
            details={"price": "El precio debe ser mayor o igual a cero."},
        )
    if price > 999_999_999:
        raise ValidationAppError(
            "El precio supera el máximo permitido.",
            details={"price": "Máximo $999.999.999 COP."},
        )
    return price


def format_cop(value: int | None) -> str:
    if value is None:
        return "$0 COP"
    return f"${int(value):,}".replace(",", ".") + " COP"


def iso_to_display(value: str | None) -> str:
    if not value:
        return "—"
    try:
        dt = datetime.fromisoformat(value.replace("Z", "+00:00"))
        return dt.astimezone(timezone.utc).strftime("%d/%m/%Y %H:%M UTC")
    except ValueError:
        return value


def truncate(value: str, length: int = 120) -> str:
    value = value.strip()
    if len(value) <= length:
        return value
    return value[: length - 1].rstrip() + "…"
