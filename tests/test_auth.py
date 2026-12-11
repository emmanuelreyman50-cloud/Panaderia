"""Pruebas de autenticación del administrador único."""

from __future__ import annotations

import sqlite3

from tests.conftest import (
    ADMIN_EMAIL,
    ADMIN_PASSWORD,
    login_admin,
    setup_admin,
    sync_csrf,
)


def test_setup_status_before_and_after(client):
    data = client.get("/api/admin/setup-status").json()["data"]
    assert data == {"initialized": False}

    setup_admin(client)

    data = client.get("/api/admin/setup-status").json()["data"]
    assert data == {"initialized": True}


def test_setup_returns_recovery_code_only_once(client):
    code = setup_admin(client)
    assert len(code.replace("-", "")) == 12
    assert code.count("-") == 2

    sync_csrf(client)
    response = client.post(
        "/api/admin/setup",
        json={
            "email": "otro@panaderia.test",
            "password": "otra-clave-2026",
            "password_confirm": "otra-clave-2026",
        },
    )
    assert response.status_code == 409
    body = response.json()
    assert body["ok"] is False
    assert body["error"]["code"] == "already_initialized"
    assert "recovery_code" not in response.text


def test_setup_validates_password_and_confirmation(client):
    sync_csrf(client)
    short = client.post(
        "/api/admin/setup",
        json={
            "email": ADMIN_EMAIL,
            "password": "corta",
            "password_confirm": "corta",
        },
    )
    assert short.status_code == 422
    assert "password" in short.json()["error"]["details"]

    mismatch = client.post(
        "/api/admin/setup",
        json={
            "email": ADMIN_EMAIL,
            "password": ADMIN_PASSWORD,
            "password_confirm": "otra-clave-distinta",
        },
    )
    assert mismatch.status_code == 422
    assert "password_confirm" in mismatch.json()["error"]["details"]


def test_login_and_session_cookies(client):
    setup_admin(client)
    response = login_admin(client)
    assert response.status_code == 200, response.text
    body = response.json()["data"]
    assert body["admin"]["email"] == ADMIN_EMAIL

    cookies = response.headers.get_list("set-cookie")
    session_cookie = next(item for item in cookies if item.startswith("tienda_session="))
    assert "HttpOnly" in session_cookie
    assert "SameSite=lax" in session_cookie
    csrf_cookie = next(item for item in cookies if item.startswith("csrf_token="))
    assert "HttpOnly" not in csrf_cookie

    session = client.get("/api/admin/session")
    assert session.status_code == 200
    assert session.json()["data"]["admin"]["email"] == ADMIN_EMAIL


def test_login_rejects_invalid_credentials(client):
    setup_admin(client)

    response = login_admin(client, password="clave-incorrecta")
    assert response.status_code == 401
    assert response.json()["error"]["code"] == "invalid_credentials"

    response = login_admin(client, email="nadie@panaderia.test")
    assert response.status_code == 401


def test_logout_invalidates_session(client):
    setup_admin(client)
    login_admin(client)

    response = client.post("/api/admin/logout", headers={"X-CSRF-Token": client.cookies.get("csrf_token")})
    assert response.status_code == 200

    protected = client.get("/api/admin/dashboard")
    assert protected.status_code == 401
    assert protected.json()["error"]["code"] == "not_authenticated"


def test_recovery_code_resets_password_and_is_single_use(client):
    code = setup_admin(client)
    login_admin(client)

    sync_csrf(client)
    response = client.post(
        "/api/admin/recover",
        json={
            "email": ADMIN_EMAIL,
            "recovery_code": code,
            "new_password": "nueva-clave-2026",
            "new_password_confirm": "nueva-clave-2026",
        },
    )
    assert response.status_code == 200, response.text

    assert login_admin(client, password=ADMIN_PASSWORD).status_code == 401
    assert login_admin(client, password="nueva-clave-2026").status_code == 200

    sync_csrf(client)
    reused = client.post(
        "/api/admin/recover",
        json={
            "email": ADMIN_EMAIL,
            "recovery_code": code,
            "new_password": "tercera-clave-2026",
            "new_password_confirm": "tercera-clave-2026",
        },
    )
    assert reused.status_code == 400
    assert reused.json()["error"]["code"] == "invalid_recovery"


def test_recovery_rejects_invalid_code(client):
    setup_admin(client)
    sync_csrf(client)
    response = client.post(
        "/api/admin/recover",
        json={
            "email": ADMIN_EMAIL,
            "recovery_code": "AAAA-BBBB-CCCC",
            "new_password": "nueva-clave-2026",
            "new_password_confirm": "nueva-clave-2026",
        },
    )
    assert response.status_code == 400
    assert response.json()["error"]["code"] == "invalid_recovery"


def test_regenerate_recovery_code_invalidates_previous(client):
    first_code = setup_admin(client)
    login_admin(client)

    wrong = client.post(
        "/api/admin/recovery-code",
        json={"current_password": "incorrecta"},
        headers={"X-CSRF-Token": client.cookies.get("csrf_token")},
    )
    assert wrong.status_code == 422
    assert "current_password" in wrong.json()["error"]["details"]

    regenerated = client.post(
        "/api/admin/recovery-code",
        json={"current_password": ADMIN_PASSWORD},
        headers={"X-CSRF-Token": client.cookies.get("csrf_token")},
    )
    assert regenerated.status_code == 200, regenerated.text
    new_code = regenerated.json()["data"]["recovery_code"]
    assert new_code != first_code

    sync_csrf(client)
    old = client.post(
        "/api/admin/recover",
        json={
            "email": ADMIN_EMAIL,
            "recovery_code": first_code,
            "new_password": "nueva-clave-2026",
            "new_password_confirm": "nueva-clave-2026",
        },
    )
    assert old.status_code == 400

    sync_csrf(client)
    good = client.post(
        "/api/admin/recover",
        json={
            "email": ADMIN_EMAIL,
            "recovery_code": new_code,
            "new_password": "nueva-clave-2026",
            "new_password_confirm": "nueva-clave-2026",
        },
    )
    assert good.status_code == 200, good.text


def test_expired_session_is_rejected(client, app_settings):
    setup_admin(client)
    login_admin(client)

    with sqlite3.connect(app_settings.database_path) as connection:
        connection.execute("UPDATE sessions SET expires_at = 0")
        connection.commit()

    response = client.get("/api/admin/dashboard")
    assert response.status_code == 401
    assert response.json()["error"]["code"] == "not_authenticated"
