"""Configuración central de la aplicación.

Las rutas se calculan a partir de la carpeta del proyecto para que la tienda
sea portable. Pueden sobrescribirse mediante variables de entorno, lo que
también facilita las pruebas automatizadas.
"""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path


BASE_DIR = Path(__file__).resolve().parent.parent

try:
    from dotenv import load_dotenv

    load_dotenv(BASE_DIR / ".env")
except Exception:  # pragma: no cover - la aplicación funciona sin .env
    pass


def _env_bool(name: str, default: bool = False) -> bool:
    value = os.getenv(name)
    if value is None:
        return default
    return value.strip().lower() in {"1", "true", "yes", "si", "sí", "on"}


def _env_int(name: str, default: int) -> int:
    value = os.getenv(name)
    if value is None or not value.strip():
        return default
    try:
        return int(value)
    except ValueError:
        return default


@dataclass(frozen=True)
class Settings:
    """Configuración inmutable de una instancia de la tienda."""

    base_dir: Path = BASE_DIR
    database_path: Path = BASE_DIR / "database" / "tienda.db"
    storage_dir: Path = BASE_DIR / "storage"
    static_dir: Path = BASE_DIR / "frontend" / "static"
    templates_dir: Path = BASE_DIR / "frontend" / "templates"
    session_cookie_name: str = "tienda_session"
    csrf_cookie_name: str = "csrf_token"
    session_inactivity_seconds: int = 8 * 60 * 60
    session_cookie_secure: bool = False
    max_image_bytes: int = 5 * 1024 * 1024
    max_backup_upload_bytes: int = 200 * 1024 * 1024
    contact_rate_limit: int = 5
    contact_rate_window_seconds: int = 10 * 60
    app_name: str = "Tienda de Pan"
    app_version: str = "1.0.0"
    debug: bool = False

    @classmethod
    def from_env(cls) -> "Settings":
        """Crea la configuración leyendo variables de entorno opcionales."""

        database_path = Path(
            os.getenv("TIENDA_DATABASE_PATH", str(BASE_DIR / "database" / "tienda.db"))
        )
        storage_dir = Path(os.getenv("TIENDA_STORAGE_DIR", str(BASE_DIR / "storage")))

        if not database_path.is_absolute():
            database_path = BASE_DIR / database_path
        if not storage_dir.is_absolute():
            storage_dir = BASE_DIR / storage_dir

        return cls(
            base_dir=BASE_DIR,
            database_path=database_path.resolve(),
            storage_dir=storage_dir.resolve(),
            static_dir=(BASE_DIR / "frontend" / "static").resolve(),
            templates_dir=(BASE_DIR / "frontend" / "templates").resolve(),
            session_cookie_secure=_env_bool("TIENDA_SECURE_COOKIES", False),
            max_image_bytes=_env_int("TIENDA_MAX_IMAGE_BYTES", 5 * 1024 * 1024),
            max_backup_upload_bytes=_env_int(
                "TIENDA_MAX_BACKUP_UPLOAD_BYTES", 200 * 1024 * 1024
            ),
            contact_rate_limit=_env_int("TIENDA_CONTACT_RATE_LIMIT", 5),
            contact_rate_window_seconds=_env_int(
                "TIENDA_CONTACT_RATE_WINDOW_SECONDS", 10 * 60
            ),
            debug=_env_bool("TIENDA_DEBUG", False),
        )

    @property
    def products_dir(self) -> Path:
        return self.storage_dir / "productos"

    @property
    def categories_dir(self) -> Path:
        return self.storage_dir / "categorias"

    @property
    def logo_dir(self) -> Path:
        return self.storage_dir / "logo"

    @property
    def backups_dir(self) -> Path:
        return self.storage_dir / "backups"

    def ensure_directories(self) -> None:
        """Crea las carpetas necesarias sin tocar archivos existentes."""

        for directory in (
            self.database_path.parent,
            self.storage_dir,
            self.products_dir,
            self.categories_dir,
            self.logo_dir,
            self.backups_dir,
            self.static_dir,
            self.templates_dir,
        ):
            directory.mkdir(parents=True, exist_ok=True)

    def as_public_dict(self) -> dict[str, object]:
        """Datos de configuración seguros para diagnósticos locales."""

        return {
            "app_name": self.app_name,
            "app_version": self.app_version,
            "database_path": str(self.database_path),
            "storage_dir": str(self.storage_dir),
            "secure_cookies": self.session_cookie_secure,
        }
