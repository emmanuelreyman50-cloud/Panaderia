from __future__ import annotations

from pathlib import Path
from typing import Any

import pytest
from fastapi.testclient import TestClient

from app.config import BASE_DIR, Settings
from app.main import create_app

ASSETS = Path(__file__).parent / "assets"
ADMIN_EMAIL = "admin@panaderia.test"
ADMIN_PASSWORD = "horno-seguro-2026"


@pytest.fixture()
def app_settings(tmp_path: Path) -> Settings:
    return Settings(
        base_dir=tmp_path,
        database_path=tmp_path / "database" / "tienda.db",
        storage_dir=tmp_path / "storage",
        static_dir=BASE_DIR / "frontend" / "static",
        templates_dir=BASE_DIR / "frontend" / "templates",
        session_cookie_secure=False,
        max_image_bytes=5 * 1024 * 1024,
        max_backup_upload_bytes=50 * 1024 * 1024,
        contact_rate_limit=3,
        contact_rate_window_seconds=60,
        app_version="1.0.0-test",
        debug=False,
    )


@pytest.fixture()
def client(app_settings: Settings) -> TestClient:
    app = create_app(app_settings)
    with TestClient(app) as test_client:
        yield test_client


@pytest.fixture()
def png_bytes() -> bytes:
    return (ASSETS / "sample.png").read_bytes()


@pytest.fixture()
def jpg_bytes() -> bytes:
    return (ASSETS / "sample.jpg").read_bytes()


def sync_csrf(client: TestClient) -> str:
    token = client.cookies.get("csrf_token")
    if not token:
        response = client.get("/api/auth/csrf")
        token = response.json()["data"]["csrf_token"]
    client.headers["X-CSRF-Token"] = token
    return token


def setup_admin(
    client: TestClient,
    *,
    email: str = ADMIN_EMAIL,
    password: str = ADMIN_PASSWORD,
) -> str:
    sync_csrf(client)
    response = client.post(
        "/api/admin/setup",
        json={"email": email, "password": password, "password_confirm": password},
    )
    assert response.status_code == 201, response.text
    sync_csrf(client)
    return response.json()["data"]["recovery_code"]


def login_admin(
    client: TestClient,
    *,
    email: str = ADMIN_EMAIL,
    password: str = ADMIN_PASSWORD,
):
    sync_csrf(client)
    response = client.post(
        "/api/admin/login", json={"email": email, "password": password}
    )
    sync_csrf(client)
    return response


def authenticated_client(
    client: TestClient,
    *,
    email: str = ADMIN_EMAIL,
    password: str = ADMIN_PASSWORD,
) -> TestClient:
    setup_admin(client, email=email, password=password)
    response = login_admin(client, email=email, password=password)
    assert response.status_code == 200, response.text
    return client


def create_category(
    client: TestClient,
    *,
    name: str = "Panes de mesa",
    description: str = "Hogazas y panes de todos los días.",
    is_active: bool = True,
    image: bytes | None = None,
    image_name: str = "categoria.png",
    image_type: str = "image/png",
):
    data = {
        "name": name,
        "description": description,
        "is_active": "true" if is_active else "false",
    }
    files = (
        {"image": (image_name, image, image_type)} if image is not None else None
    )
    return client.post("/api/admin/categories", data=data, files=files)


def create_product(
    client: TestClient,
    category_id: int,
    *,
    name: str = "Pan campesino",
    description: str = "Pan de masa madre con corteza crujiente y miga suave.",
    price: int = 8500,
    is_active: bool = True,
    image: bytes | None = None,
    image_name: str = "producto.png",
    image_type: str = "image/png",
):
    data = {
        "name": name,
        "description": description,
        "price": str(price),
        "category_id": str(category_id),
        "is_active": "true" if is_active else "false",
    }
    files = (
        {"image": (image_name, image, image_type)} if image is not None else None
    )
    return client.post("/api/admin/products", data=data, files=files)


def response_data(response) -> Any:
    assert response.status_code < 400, response.text
    return response.json()["data"]
