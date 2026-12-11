"""Aplicación FastAPI de la Tienda de Pan."""

from __future__ import annotations

import logging
import secrets
from contextlib import asynccontextmanager
from typing import Any

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.gzip import GZipMiddleware
from fastapi.responses import HTMLResponse, JSONResponse, PlainTextResponse
from fastapi.staticfiles import StaticFiles
from starlette.exceptions import HTTPException as StarletteHTTPException
from starlette.templating import Jinja2Templates

from app.api import (
    admin_backups,
    admin_categories,
    admin_dashboard,
    admin_products,
    admin_settings,
    auth,
    public,
)
from app.config import Settings
from app.db.connection import database, init_database
from app.errors import AppError
from app.pages import router as pages_router
from app.repositories import settings_repo
from app.security.csrf import generate_csrf_token
from app.security.rate_limit import RateLimiter
from app.services import serializers
from app.utils.text import format_cop, iso_to_display

logger = logging.getLogger(__name__)

CSP = (
    "default-src 'self'; "
    "base-uri 'self'; "
    "object-src 'none'; "
    "frame-ancestors 'none'; "
    "form-action 'self'; "
    "img-src 'self' data:; "
    "font-src 'self'; "
    "style-src 'self'; "
    "script-src 'self'; "
    "connect-src 'self'"
)


def _error_page(
    request: Request,
    *,
    status_code: int,
    title: str,
    message: str,
) -> HTMLResponse:
    """Renderiza una página de error sin depender de datos críticos."""

    templates: Jinja2Templates | None = getattr(
        request.app.state, "templates", None
    )
    store = {
        "business_name": "Tienda de Pan",
        "description": "",
        "logo_url": None,
        "phone": "",
        "email": "",
        "address": "",
        "facebook": "",
        "instagram": "",
        "whatsapp": "",
    }
    if templates is None:
        return HTMLResponse(
            f"<h1>{title}</h1><p>{message}</p>", status_code=status_code
        )
    try:
        with database(request.app.state.settings) as connection:
            store = serializers.settings_to_public(
                settings_repo.get_settings(connection)
            )
    except Exception:
        logger.warning("No fue posible cargar la tienda para la página de error")
    context: dict[str, Any] = {
        "store": store,
        "active_page": "",
        "current_year": 2026,
        "default_logo": "/static/img/brand-mark.svg",
        "page_title": title,
        "page_description": message,
        "error_code": str(status_code),
        "error_title": title,
        "error_message": message,
        "show_catalog_link": True,
    }
    response = templates.TemplateResponse(
        request=request,
        name="public/error.html",
        context=context,
        status_code=status_code,
    )
    response.headers["Cache-Control"] = "no-store"
    return response


def create_app(settings: Settings | None = None) -> FastAPI:
    app_settings = settings or Settings.from_env()
    app_settings.ensure_directories()

    @asynccontextmanager
    async def lifespan(application: FastAPI):
        init_database(application.state.settings)
        logger.info(
            "Tienda de Pan iniciada. Base de datos: %s",
            application.state.settings.database_path,
        )
        yield

    app = FastAPI(
        title="Tienda de Pan",
        description="Tienda virtual de panadería con panel administrativo.",
        version=app_settings.app_version,
        docs_url="/api/docs" if app_settings.debug else None,
        redoc_url=None,
        openapi_url="/api/openapi.json" if app_settings.debug else None,
        lifespan=lifespan,
    )
    app.state.settings = app_settings
    app.state.contact_rate_limiter = RateLimiter(
        app_settings.contact_rate_limit,
        app_settings.contact_rate_window_seconds,
    )

    templates = Jinja2Templates(directory=str(app_settings.templates_dir))
    templates.env.filters["cop"] = format_cop
    templates.env.filters["date_display"] = iso_to_display
    templates.env.globals["media_url"] = serializers.media_url
    app.state.templates = templates

    app.add_middleware(GZipMiddleware, minimum_size=1200)

    @app.middleware("http")
    async def security_middleware(request: Request, call_next):
        response = await call_next(request)
        response.headers.setdefault("Content-Security-Policy", CSP)
        response.headers.setdefault("X-Content-Type-Options", "nosniff")
        response.headers.setdefault("X-Frame-Options", "DENY")
        response.headers.setdefault(
            "Referrer-Policy", "strict-origin-when-cross-origin"
        )
        response.headers.setdefault(
            "Permissions-Policy", "geolocation=(), camera=(), microphone=()"
        )
        response.headers.setdefault("X-XSS-Protection", "0")
        if app_settings.session_cookie_secure:
            response.headers.setdefault(
                "Strict-Transport-Security", "max-age=31536000; includeSubDomains"
            )

        path = request.url.path
        if path.startswith("/api/") or path.startswith("/admin"):
            response.headers.setdefault("Cache-Control", "no-store")
        elif path.startswith("/producto/") or path == "/categorias":
            response.headers.setdefault(
                "Cache-Control", "public, max-age=60, must-revalidate"
            )

        accept = request.headers.get("accept", "")
        if (
            request.method == "GET"
            and "text/html" in accept
            and not request.cookies.get(app_settings.csrf_cookie_name)
            and not path.startswith(("/static/", "/media/"))
        ):
            token = generate_csrf_token()
            response.set_cookie(
                key=app_settings.csrf_cookie_name,
                value=token,
                max_age=app_settings.session_inactivity_seconds,
                httponly=False,
                secure=app_settings.session_cookie_secure,
                samesite="lax",
                path="/",
            )
        return response

    @app.exception_handler(AppError)
    async def app_error_handler(request: Request, exc: AppError) -> JSONResponse:
        return JSONResponse(
            status_code=exc.status_code,
            content=exc.to_dict(),
            headers={"Cache-Control": "no-store"},
        )

    @app.exception_handler(RequestValidationError)
    async def validation_error_handler(
        request: Request, exc: RequestValidationError
    ) -> JSONResponse:
        details: dict[str, str] = {}
        for error in exc.errors():
            location = [str(part) for part in error.get("loc", []) if part != "body"]
            field = ".".join(location) or "solicitud"
            details[field] = "El valor enviado no es válido."
        return JSONResponse(
            status_code=422,
            content={
                "ok": False,
                "error": {
                    "code": "validation_error",
                    "message": "Revisa los datos ingresados e inténtalo de nuevo.",
                    "details": details,
                },
            },
            headers={"Cache-Control": "no-store"},
        )

    @app.exception_handler(StarletteHTTPException)
    async def http_error_handler(
        request: Request, exc: StarletteHTTPException
    ) -> Any:
        path = request.url.path
        if path.startswith(("/api/", "/media/", "/static/")):
            if path.startswith("/api/"):
                return JSONResponse(
                    status_code=exc.status_code,
                    content={
                        "ok": False,
                        "error": {
                            "code": "http_error",
                            "message": (
                                "El recurso solicitado no existe."
                                if exc.status_code == 404
                                else "No fue posible completar la solicitud."
                            ),
                        },
                    },
                )
            return PlainTextResponse("Archivo no encontrado.", status_code=exc.status_code)
        if exc.status_code == 404:
            return _error_page(
                request,
                status_code=404,
                title="Página no encontrada",
                message="La dirección que buscas no existe o fue movida.",
            )
        return _error_page(
            request,
            status_code=exc.status_code,
            title="No fue posible completar la solicitud",
            message="Ocurrió un problema al procesar la solicitud.",
        )

    @app.exception_handler(Exception)
    async def unhandled_error_handler(request: Request, exc: Exception) -> Any:
        logger.exception("Error no controlado en %s", request.url.path)
        if request.url.path.startswith("/api/"):
            return JSONResponse(
                status_code=500,
                content={
                    "ok": False,
                    "error": {
                        "code": "internal_error",
                        "message": "Ocurrió un error interno. Inténtalo de nuevo.",
                    },
                },
            )
        return _error_page(
            request,
            status_code=500,
            title="Algo salió mal",
            message="Ocurrió un error interno. Inténtalo de nuevo en unos momentos.",
        )

    app.mount(
        "/static",
        StaticFiles(directory=str(app_settings.static_dir)),
        name="static",
    )
    app.mount(
        "/media/productos",
        StaticFiles(directory=str(app_settings.products_dir)),
        name="media-products",
    )
    app.mount(
        "/media/categorias",
        StaticFiles(directory=str(app_settings.categories_dir)),
        name="media-categories",
    )
    app.mount(
        "/media/logo",
        StaticFiles(directory=str(app_settings.logo_dir)),
        name="media-logo",
    )

    app.include_router(public.router)
    app.include_router(auth.router)
    app.include_router(auth.admin_router)
    app.include_router(admin_dashboard.router)
    app.include_router(admin_products.router)
    app.include_router(admin_categories.router)
    app.include_router(admin_settings.router)
    app.include_router(admin_backups.router)
    app.include_router(pages_router)

    @app.get("/api/health", tags=["Sistema"])
    def health(request: Request) -> dict[str, Any]:
        return {
            "ok": True,
            "data": {
                "status": "ok",
                "app": "Tienda de Pan",
                "version": app_settings.app_version,
            },
        }

    return app


app = create_app()
