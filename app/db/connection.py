"""Conexión SQLite y preparación del esquema."""

from __future__ import annotations

import logging
import sqlite3
from contextlib import contextmanager
from pathlib import Path
from typing import Iterator

from app.config import Settings
from app.utils.text import utc_now_iso

logger = logging.getLogger(__name__)

SCHEMA_VERSION = 1
SCHEMA_FILE = Path(__file__).with_name("schema.sql")


def connect(settings: Settings) -> sqlite3.Connection:
    """Abre una conexión SQLite configurada para la aplicación."""

    settings.database_path.parent.mkdir(parents=True, exist_ok=True)
    connection = sqlite3.connect(
        settings.database_path,
        timeout=30,
        check_same_thread=False,
    )
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys = ON")
    connection.execute("PRAGMA busy_timeout = 30000")
    return connection


@contextmanager
def database(settings: Settings) -> Iterator[sqlite3.Connection]:
    """Contexto transaccional: confirma al salir o revierte ante errores."""

    connection = connect(settings)
    try:
        yield connection
        connection.commit()
    except Exception:
        connection.rollback()
        raise
    finally:
        connection.close()


def _table_exists(connection: sqlite3.Connection, table: str) -> bool:
    row = connection.execute(
        "SELECT 1 FROM sqlite_master WHERE type = 'table' AND name = ?",
        (table,),
    ).fetchone()
    return row is not None


def init_database(settings: Settings) -> None:
    """Crea o actualiza la base de datos de forma idempotente.

    Antes de futuras migraciones de esquema se deberá generar un respaldo
    preventivo. La versión actual es la 1 y no modifica datos existentes.
    """

    settings.ensure_directories()
    schema = SCHEMA_FILE.read_text(encoding="utf-8")

    with database(settings) as connection:
        current = int(connection.execute("PRAGMA user_version").fetchone()[0])
        if current > SCHEMA_VERSION:
            raise RuntimeError(
                "La base de datos pertenece a una versión más reciente de la tienda."
            )

        connection.executescript(schema)
        connection.execute(f"PRAGMA user_version = {SCHEMA_VERSION}")

        exists = connection.execute(
            "SELECT id FROM store_settings WHERE id = 1"
        ).fetchone()
        if exists is None:
            connection.execute(
                """
                INSERT INTO store_settings (
                    id, business_name, description, phone, email, address,
                    facebook, instagram, whatsapp, logo_path, updated_at
                ) VALUES (1, ?, ?, '', '', '', '', '', '', NULL, ?)
                """,
                (
                    "Tienda de Pan",
                    "Pan artesanal horneado cada día con ingredientes seleccionados.",
                    utc_now_iso(),
                ),
            )

    logger.info("Base de datos preparada en %s", settings.database_path)


def get_user_version(settings: Settings) -> int:
    with database(settings) as connection:
        return int(connection.execute("PRAGMA user_version").fetchone()[0])
