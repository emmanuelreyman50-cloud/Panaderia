"""Rutas públicas de la tienda."""

from __future__ import annotations

import sqlite3
from typing import Any

from fastapi import APIRouter, Depends, Query, Request

from app.api.dependencies import client_key, get_db, get_settings, verify_public_csrf
from app.config import Settings
from app.errors import AppError
from app.repositories import categories_repo, messages_repo, products_repo, settings_repo
from app.schemas.commerce import ContactRequest
from app.services import (
    category_service,
    message_service,
    product_service,
    serializers,
)


router = APIRouter(prefix="/api/public", tags=["Tienda pública"])


def ok(data: Any) -> dict[str, Any]:
    return {"ok": True, "data": data}


@router.get("/settings")
def public_settings(connection: sqlite3.Connection = Depends(get_db)) -> dict[str, Any]:
    return ok(serializers.settings_to_public(settings_repo.get_settings(connection)))


@router.get("/home")
def home_data(connection: sqlite3.Connection = Depends(get_db)) -> dict[str, Any]:
    store = serializers.settings_to_public(settings_repo.get_settings(connection))
    categories = [
        serializers.category_to_public(item)
        for item in categories_repo.list_categories(connection, active_only=True)[:6]
    ]
    featured = product_service.get_featured_products(connection, limit=8)
    counts = products_repo.count_products(connection)
    return ok(
        {
            "store": store,
            "categories": categories,
            "featured_products": featured,
            "product_count": counts["total"],
            "message": "Pan artesanal, horneado con calma.",
        }
    )


@router.get("/categories")
def public_categories(
    connection: sqlite3.Connection = Depends(get_db),
) -> dict[str, Any]:
    return ok(category_service.get_categories_public(connection))


@router.get("/products/featured")
def public_featured_products(
    limit: int = Query(default=8, ge=1, le=24),
    connection: sqlite3.Connection = Depends(get_db),
) -> dict[str, Any]:
    return ok(product_service.get_featured_products(connection, limit=limit))


@router.get("/products")
def public_products(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=12, ge=1, le=24),
    search: str = Query(default="", max_length=100),
    category: str = Query(default="", max_length=100),
    connection: sqlite3.Connection = Depends(get_db),
) -> dict[str, Any]:
    result = product_service.list_public_products(
        connection,
        page=page,
        page_size=page_size,
        search=search.strip(),
        category_slug=category.strip(),
    )
    return ok(result)


@router.get("/products/{slug}")
def public_product_detail(
    slug: str,
    connection: sqlite3.Connection = Depends(get_db),
) -> dict[str, Any]:
    return ok(product_service.get_product_public(connection, slug))


@router.post("/contact", status_code=201)
def contact(
    payload: ContactRequest,
    request: Request,
    settings: Settings = Depends(get_settings),
    connection: sqlite3.Connection = Depends(get_db),
    _csrf: None = Depends(verify_public_csrf),
) -> dict[str, Any]:
    limiter = request.app.state.contact_rate_limiter
    key = client_key(request)
    if not limiter.allow(key):
        retry_after = limiter.retry_after(key)
        raise AppError(
            429,
            "Has enviado varios mensajes en poco tiempo. Espera unos minutos antes de intentarlo de nuevo.",
            code="rate_limited",
            details={"retry_after_seconds": retry_after},
        )

    saved, message = message_service.submit_contact_message(
        connection,
        name=payload.name,
        email=payload.email,
        message=payload.message,
        honeypot=payload.website,
    )
    if not saved:
        return ok(
            {
                "message": "Gracias por escribirnos. Revisaremos tu mensaje pronto.",
                "stored": False,
            }
        )
    return ok(
        {
            "message": "Gracias por escribirnos. Revisaremos tu mensaje pronto.",
            "stored": True,
            "contact_message": message,
        }
    )
