"""Rutas HTML de la tienda pública y del panel administrativo."""

from __future__ import annotations

import html
import sqlite3
from typing import Any

from fastapi import APIRouter, Depends, Request
from fastapi.responses import HTMLResponse, PlainTextResponse, RedirectResponse, Response

from app.api.dependencies import get_db, get_settings
from app.config import Settings
from app.errors import NotFoundError
from app.repositories import categories_repo, products_repo, settings_repo
from app.services import auth_service, product_service, serializers
from app.utils.text import utc_now


router = APIRouter(tags=["Páginas"])


def _store(connection: sqlite3.Connection) -> dict[str, Any]:
    return serializers.settings_to_public(settings_repo.get_settings(connection))


def _public_categories(connection: sqlite3.Connection) -> list[dict[str, Any]]:
    return [
        serializers.category_to_public(item)
        for item in categories_repo.list_categories(connection, active_only=True)
    ]


def _base_context(store: dict[str, Any], *, active_page: str = "") -> dict[str, Any]:
    return {
        "store": store,
        "active_page": active_page,
        "current_year": utc_now().year,
        "default_logo": "/static/img/brand-mark.svg",
    }


def _render(
    request: Request,
    name: str,
    context: dict[str, Any],
    *,
    status_code: int = 200,
    no_store: bool = False,
) -> HTMLResponse:
    templates = request.app.state.templates
    response = templates.TemplateResponse(
        request=request, name=name, context=context, status_code=status_code
    )
    if no_store:
        response.headers["Cache-Control"] = "no-store"
    return response


@router.get("/", response_class=HTMLResponse)
def home_page(
    request: Request,
    connection: sqlite3.Connection = Depends(get_db),
) -> HTMLResponse:
    store = _store(connection)
    context = _base_context(store, active_page="inicio")
    context.update(
        {
            "page_title": f"{store['business_name']} | Pan artesanal",
            "page_description": store["description"][:160]
            or "Pan artesanal horneado cada día.",
            "canonical": str(request.url_for("home_page")),
        }
    )
    return _render(request, "public/index.html", context)


@router.get("/catalogo", response_class=HTMLResponse)
def catalog_page(
    request: Request,
    connection: sqlite3.Connection = Depends(get_db),
) -> HTMLResponse:
    store = _store(connection)
    context = _base_context(store, active_page="catalogo")
    context.update(
        {
            "page_title": f"Catálogo de productos | {store['business_name']}",
            "page_description": "Explora todos los panes y productos disponibles de la panadería.",
            "canonical": str(request.url_for("catalog_page")),
            "categories": _public_categories(connection),
        }
    )
    return _render(request, "public/catalogo.html", context)


@router.get("/categorias", response_class=HTMLResponse)
def categories_page(
    request: Request,
    connection: sqlite3.Connection = Depends(get_db),
) -> HTMLResponse:
    store = _store(connection)
    context = _base_context(store, active_page="categorias")
    context.update(
        {
            "page_title": f"Categorías | {store['business_name']}",
            "page_description": "Descubre las categorías de panes artesanales, bollería y más.",
            "canonical": str(request.url_for("categories_page")),
            "categories": _public_categories(connection),
        }
    )
    return _render(request, "public/categorias.html", context)


@router.get("/contacto", response_class=HTMLResponse)
def contact_page(
    request: Request,
    connection: sqlite3.Connection = Depends(get_db),
) -> HTMLResponse:
    store = _store(connection)
    context = _base_context(store, active_page="contacto")
    context.update(
        {
            "page_title": f"Contacto | {store['business_name']}",
            "page_description": "Comunícate con la panadería: teléfono, correo, dirección y formulario de contacto.",
            "canonical": str(request.url_for("contact_page")),
        }
    )
    return _render(request, "public/contacto.html", context)


@router.get("/producto/{slug}", response_class=HTMLResponse, name="product_page")
def product_page(
    slug: str,
    request: Request,
    connection: sqlite3.Connection = Depends(get_db),
) -> HTMLResponse:
    store = _store(connection)
    try:
        product = product_service.get_product_public(connection, slug)
    except NotFoundError:
        context = _base_context(store, active_page="catalogo")
        context.update(
            {
                "page_title": f"Producto no encontrado | {store['business_name']}",
                "page_description": "El producto solicitado no existe.",
                "error_code": "404",
                "error_title": "Este pan se fue del horno",
                "error_message": "El producto que buscas no existe o cambió de dirección.",
                "show_catalog_link": True,
            }
        )
        return _render(request, "public/error.html", context, status_code=404)

    canonical = str(request.url_for("product_page", slug=product["slug"]))
    context = _base_context(store, active_page="catalogo")
    context.update(
        {
            "page_title": f"{product['name']} | {store['business_name']}",
            "page_description": product["short_description"]
            or f"Conoce {product['name']} en {store['business_name']}.",
            "canonical": canonical,
            "product": product,
            "og_image": (
                str(request.base_url).rstrip("/") + product["image_url"]
                if product.get("image_url")
                else None
            ),
        }
    )
    return _render(request, "public/producto.html", context)


@router.get("/admin", include_in_schema=False)
def admin_entry(
    request: Request,
    connection: sqlite3.Connection = Depends(get_db),
) -> RedirectResponse:
    if not auth_service.admin_exists(connection):
        return RedirectResponse("/admin/configuracion-inicial", status_code=303)
    authenticated = auth_service.get_authenticated_session(
        connection,
        request.app.state.settings,
        request.cookies.get(request.app.state.settings.session_cookie_name),
    )
    if authenticated:
        return RedirectResponse("/admin/panel", status_code=303)
    return RedirectResponse("/admin/iniciar-sesion", status_code=303)


def _admin_redirect(
    request: Request,
    connection: sqlite3.Connection,
    *,
    target: str,
) -> RedirectResponse:
    response = RedirectResponse(target, status_code=303)
    response.headers["Cache-Control"] = "no-store"
    return response


@router.get("/admin/configuracion-inicial", response_class=HTMLResponse)
def setup_page(
    request: Request,
    connection: sqlite3.Connection = Depends(get_db),
) -> Response:
    if auth_service.admin_exists(connection):
        return _admin_redirect(request, connection, target="/admin/iniciar-sesion")
    store = _store(connection)
    context = _base_context(store)
    context.update(
        {
            "page_title": "Configuración inicial",
            "page_description": "Crea la cuenta del administrador de la tienda.",
        }
    )
    return _render(request, "admin/setup.html", context, no_store=True)


@router.get("/admin/iniciar-sesion", response_class=HTMLResponse)
def login_page(
    request: Request,
    connection: sqlite3.Connection = Depends(get_db),
) -> Response:
    if not auth_service.admin_exists(connection):
        return _admin_redirect(request, connection, target="/admin/configuracion-inicial")
    settings = request.app.state.settings
    raw_token = request.cookies.get(settings.session_cookie_name)
    authenticated = auth_service.get_authenticated_session(
        connection, settings, raw_token
    )
    if authenticated:
        return _admin_redirect(request, connection, target="/admin/panel")
    store = _store(connection)
    context = _base_context(store)
    context.update(
        {
            "page_title": "Iniciar sesión",
            "page_description": "Acceso privado al panel administrativo.",
        }
    )
    return _render(request, "admin/login.html", context, no_store=True)


@router.get("/admin/recuperar-contrasena", response_class=HTMLResponse)
def recovery_page(
    request: Request,
    connection: sqlite3.Connection = Depends(get_db),
) -> Response:
    if not auth_service.admin_exists(connection):
        return _admin_redirect(request, connection, target="/admin/configuracion-inicial")
    store = _store(connection)
    context = _base_context(store)
    context.update(
        {
            "page_title": "Recuperar contraseña",
            "page_description": "Restablece la contraseña con el código de recuperación.",
        }
    )
    return _render(request, "admin/recover.html", context, no_store=True)


def _auth_for_page(
    request: Request, connection: sqlite3.Connection
) -> dict[str, Any] | None:
    settings = request.app.state.settings
    return auth_service.get_authenticated_session(
        connection,
        settings,
        request.cookies.get(settings.session_cookie_name),
    )


@router.get("/admin/panel", response_class=HTMLResponse)
def panel_page(
    request: Request,
    connection: sqlite3.Connection = Depends(get_db),
) -> Response:
    if not auth_service.admin_exists(connection):
        return _admin_redirect(request, connection, target="/admin/configuracion-inicial")
    authenticated = _auth_for_page(request, connection)
    if authenticated is None:
        return _admin_redirect(request, connection, target="/admin/iniciar-sesion")

    store = _store(connection)
    context = _base_context(store)
    context.update(
        {
            "page_title": "Panel administrativo",
            "page_description": "Administración privada de la tienda.",
            "admin": authenticated["admin"],
        }
    )
    response = _render(request, "admin/panel.html", context, no_store=True)
    settings = request.app.state.settings
    response.set_cookie(
        key=settings.session_cookie_name,
        value=request.cookies.get(settings.session_cookie_name, ""),
        max_age=settings.session_inactivity_seconds,
        httponly=True,
        secure=settings.session_cookie_secure,
        samesite="lax",
        path="/",
    )
    response.set_cookie(
        key=settings.csrf_cookie_name,
        value=authenticated["session"]["csrf_token"],
        max_age=settings.session_inactivity_seconds,
        httponly=False,
        secure=settings.session_cookie_secure,
        samesite="lax",
        path="/",
    )
    return response


@router.get("/sitemap.xml", include_in_schema=False)
def sitemap(
    request: Request,
    connection: sqlite3.Connection = Depends(get_db),
) -> Response:
    store = _store(connection)
    urls: list[tuple[str, str, str]] = [
        (str(request.url_for("home_page")), "weekly", "1.0"),
        (str(request.url_for("catalog_page")), "daily", "0.9"),
        (str(request.url_for("categories_page")), "weekly", "0.8"),
        (str(request.url_for("contact_page")), "monthly", "0.5"),
    ]
    for category in categories_repo.list_categories(connection, active_only=True):
        url = str(request.url_for("catalog_page")) + "?categoria=" + category["slug"]
        urls.append((url, "weekly", "0.7"))
    for product in products_repo.featured_products(connection, limit=1000):
        if product.get("is_active"):
            urls.append(
                (
                    str(request.url_for("product_page", slug=product["slug"])),
                    "weekly",
                    "0.8",
                )
            )
    lines = [
        '<?xml version="1.0" encoding="UTF-8"?>',
        '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">',
    ]
    for url, changefreq, priority in urls:
        lines.append("  <url>")
        lines.append(f"    <loc>{html.escape(url)}</loc>")
        lines.append(f"    <changefreq>{changefreq}</changefreq>")
        lines.append(f"    <priority>{priority}</priority>")
        lines.append("  </url>")
    lines.append("</urlset>")
    return Response("\n".join(lines), media_type="application/xml")


@router.get("/robots.txt", include_in_schema=False)
def robots(request: Request) -> PlainTextResponse:
    sitemap_url = str(request.url_for("sitemap"))
    return PlainTextResponse(
        "User-agent: *\n"
        "Allow: /\n"
        "Disallow: /admin\n"
        "Disallow: /api/\n"
        "Disallow: /media/\n"
        f"Sitemap: {sitemap_url}\n"
    )
