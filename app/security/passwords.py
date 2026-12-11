"""Hash seguro de contraseñas y códigos de recuperación.

Se usa scrypt de la biblioteca estándar. No se almacena nunca un secreto en
texto plano y las comparaciones se realizan en tiempo constante.
"""

from __future__ import annotations

import base64
import hashlib
import hmac
import secrets
import string

from app.errors import ValidationAppError

_SCRYPT_N = 2**14
_SCRYPT_R = 8
_SCRYPT_P = 1
_SCRYPT_DKLEN = 32
_MAX_MEMORY = 64 * 1024 * 1024
_RECOVERY_ALPHABET = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"


def hash_secret(secret: str) -> str:
    salt = secrets.token_bytes(16)
    digest = hashlib.scrypt(
        secret.encode("utf-8"),
        salt=salt,
        n=_SCRYPT_N,
        r=_SCRYPT_R,
        p=_SCRYPT_P,
        dklen=_SCRYPT_DKLEN,
        maxmem=_MAX_MEMORY,
    )
    return "scrypt${}${}${}${}${}".format(
        _SCRYPT_N,
        _SCRYPT_R,
        _SCRYPT_P,
        base64.urlsafe_b64encode(salt).decode("ascii"),
        base64.urlsafe_b64encode(digest).decode("ascii"),
    )


def verify_secret(secret: str, encoded: str | None) -> bool:
    if not encoded or not isinstance(secret, str):
        return False
    try:
        algorithm, n, r, p, salt_b64, digest_b64 = encoded.split("$")
        if algorithm != "scrypt":
            return False
        salt = base64.urlsafe_b64decode(salt_b64.encode("ascii"))
        expected = base64.urlsafe_b64decode(digest_b64.encode("ascii"))
        candidate = hashlib.scrypt(
            secret.encode("utf-8"),
            salt=salt,
            n=int(n),
            r=int(r),
            p=int(p),
            dklen=len(expected),
            maxmem=_MAX_MEMORY,
        )
    except (ValueError, TypeError):
        return False
    return hmac.compare_digest(candidate, expected)


def validate_password(password: str, *, field: str = "contraseña") -> str:
    """Valida la política aprobada: mínimo 8 caracteres, sin reglas extra."""

    if not isinstance(password, str):
        raise ValidationAppError(
            "La contraseña no es válida.",
            details={field: "Formato no válido."},
        )
    if len(password) < 8:
        raise ValidationAppError(
            "La contraseña debe tener al menos 8 caracteres.",
            details={field: "Mínimo 8 caracteres."},
        )
    if len(password) > 128:
        raise ValidationAppError(
            "La contraseña no puede superar 128 caracteres.",
            details={field: "Máximo 128 caracteres."},
        )
    if password.strip() == "":
        raise ValidationAppError(
            "La contraseña no puede estar compuesta solo por espacios.",
            details={field: "Contraseña no válida."},
        )
    return password


def generate_recovery_code() -> tuple[str, str]:
    """Genera un código de recuperación y su representación agrupada.

    Retorna (código canónico, código para mostrar). Solo se persiste el hash
    del primero.
    """

    raw = "".join(secrets.choice(_RECOVERY_ALPHABET) for _ in range(12))
    display = f"{raw[0:4]}-{raw[4:8]}-{raw[8:12]}"
    return raw, display


def canonical_recovery_code(value: str) -> str:
    if not isinstance(value, str):
        return ""
    return "".join(ch for ch in value.upper() if ch.isalnum())


def normalize_recovery_input(value: str) -> str:
    canonical = canonical_recovery_code(value)
    if len(canonical) != 12:
        raise ValidationAppError(
            "El código de recuperación no es válido.",
            details={"recovery_code": "Debe contener 12 caracteres."},
        )
    return canonical


def hash_token(token: str) -> str:
    """Hash rápido para tokens aleatorios de sesión (no contraseñas)."""

    return hashlib.sha256(token.encode("utf-8")).hexdigest()
