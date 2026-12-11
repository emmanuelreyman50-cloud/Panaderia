"""Pruebas de seguridad: CSRF, autorización, cabeceras y XSS/SQLi."""

from __future__ import annotations

from tests.conftest import (
    ADMIN_EMAIL,
    ADMIN_PASSWORD,
    authenticated_client,
    create_category,
    create_product,
    response_data,
    setup_admin,
    sync_csrf,
)


def test_admin_api_requires_session(client):
    for path in (
        "/api/admin/dashboard",
        "/api/admin/products",
        "/api/admin/categories",
        "/api/admin/messages",
        "/api/admin/settings",
        "/api/admin/backups",
    ):
        response = client.get(path)
        assert response.status_code == 401, path
        assert response.json()["error"]["code"] == "not_authenticated"


def test_setup_requires_csrf(client):
    response = client.post(
        "/api/admin/setup",
        json={
            "email": ADMIN_EMAIL,
            "password": ADMIN_PASSWORD,
            "password_confirm": ADMIN_PASSWORD,
        },
    )
    assert response.status_code == 403
    assert response.json()["error"]["code"] == "csrf_error"

    client.cookies.set("csrf_token", "token-de-cookie")
    response = client.post(
        "/api/admin/setup",
        json={
            "email": ADMIN_EMAIL,
            "password": ADMIN_PASSWORD,
            "password_confirm": ADMIN_PASSWORD,
        },
        headers={"X-CSRF-Token": "otro-token"},
    )
    assert response.status_code == 403


def test_contact_requires_csrf(client):
    response = client.post(
        "/api/public/contact",
        json={
            "name": "Persona",
            "email": "persona@example.com",
            "message": "Un mensaje suficientemente largo.",
        },
    )
    assert response.status_code == 403


def test_admin_write_requires_valid_session_csrf(client):
    setup_admin(client)
    sync_csrf(client)
    client.post(
        "/api/admin/login",
        json={"email": ADMIN_EMAIL, "password": ADMIN_PASSWORD},
    )
    sync_csrf(client)

    client.headers.pop("X-CSRF-Token", None)
    missing = client.post(
        "/api/admin/categories",
        data={"name": "Sin token", "is_active": "true"},
    )
    assert missing.status_code == 403

    wrong = client.post(
        "/api/admin/categories",
        data={"name": "Token errado", "is_active": "true"},
        headers={"X-CSRF-Token": "token-que-no-corresponde"},
    )
    assert wrong.status_code == 403


def test_login_requires_csrf(client):
    setup_admin(client)
    client.headers.pop("X-CSRF-Token", None)
    response = client.post(
        "/api/admin/login",
        json={"email": ADMIN_EMAIL, "password": ADMIN_PASSWORD},
    )
    assert response.status_code == 403


def test_security_headers(client):
    page = client.get("/")
    assert "default-src 'self'" in page.headers["content-security-policy"]
    assert "script-src 'self'" in page.headers["content-security-policy"]
    assert page.headers["x-content-type-options"] == "nosniff"
    assert page.headers["x-frame-options"] == "DENY"
    assert page.headers["referrer-policy"] == "strict-origin-when-cross-origin"

    api = client.get("/api/public/home")
    assert api.headers["cache-control"] == "no-store"

    admin = client.get("/admin", follow_redirects=False)
    assert admin.headers["cache-control"] == "no-store"


def test_search_is_sql_injection_safe(client):
    authenticated_client(client)
    category = response_data(create_category(client, name="Panes"))
    response_data(create_product(client, category["id"], name="Pan de queso"))

    for search in ("%' OR 1=1 --", "' OR '1'='1", "%", "_"):
        response = client.get("/api/public/products", params={"search": search})
        assert response.status_code == 200
        assert response.json()["data"]["total"] == 0, search


def test_product_html_escapes_script_names(client):
    authenticated_client(client)
    category = response_data(create_category(client, name="Panes"))
    product = response_data(
        create_product(
            client,
            category["id"],
            name="<script>alert(1)</script>",
            description="Descripción con <b>etiquetas</b> y texto.",
        )
    )
    assert product["slug"] == "script-alert-1-script"

    page = client.get(f"/producto/{product['slug']}")
    assert page.status_code == 200
    assert "<script>alert(1)</script>" not in page.text
    assert "&lt;script&gt;alert(1)&lt;/script&gt;" in page.text
    assert "<b>etiquetas</b>" not in page.text


def test_category_html_escapes_markup(client):
    authenticated_client(client)
    response_data(
        create_category(
            client,
            name="Dulces",
            description='<img src=x onerror="alert(1)"> descripción',
        )
    )

    page = client.get("/categorias")
    assert page.status_code == 200
    assert '<img src=x onerror="alert(1)">' not in page.text
    assert "&lt;img src=x" in page.text


def test_protected_page_redirects_when_logged_out(client):
    setup_admin(client)
    response = client.get("/admin/panel", follow_redirects=False)
    assert response.status_code == 303
    assert response.headers["location"] == "/admin/iniciar-sesion"


def test_media_path_traversal_is_not_served(client):
    response = client.get("/media/productos/..%2F..%2Fdatabase%2Ftienda.db")
    assert response.status_code in {404, 400}
