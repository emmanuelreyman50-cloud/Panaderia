"""Errores de aplicación con respuestas JSON homogéneas."""

from __future__ import annotations

from typing import Any


class AppError(Exception):
    """Error controlado que se puede mostrar al usuario sin filtrar secretos."""

    def __init__(
        self,
        status_code: int,
        message: str,
        *,
        code: str = "error",
        details: dict[str, Any] | list[Any] | None = None,
    ) -> None:
        super().__init__(message)
        self.status_code = status_code
        self.message = message
        self.code = code
        self.details = details

    def to_dict(self) -> dict[str, Any]:
        error: dict[str, Any] = {"code": self.code, "message": self.message}
        if self.details is not None:
            error["details"] = self.details
        return {"ok": False, "error": error}


class NotFoundError(AppError):
    def __init__(self, message: str = "El recurso solicitado no existe.") -> None:
        super().__init__(404, message, code="not_found")


class ValidationAppError(AppError):
    def __init__(
        self,
        message: str,
        *,
        details: dict[str, Any] | list[Any] | None = None,
        status_code: int = 422,
        code: str = "validation_error",
    ) -> None:
        super().__init__(status_code, message, code=code, details=details)


class ConflictError(AppError):
    def __init__(
        self,
        message: str,
        *,
        code: str = "conflict",
        details: dict[str, Any] | list[Any] | None = None,
    ) -> None:
        super().__init__(409, message, code=code, details=details)
