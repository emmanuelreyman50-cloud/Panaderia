"""Pruebas de la configuración de la tienda y el logo."""

from __future__ import annotations

from tests.conftest import authenticated_client, response_data


def test_get_and_update_store_settings(client):
    authenticated_client(client)

    current = response_data(client.get("/api/admin/settings"))
    assert current["business_name"] == "Tienda de Pan"

    response = client.put(
        "/api/admin/settings",
        json={
            "business_name": "Panadería La Espiga",
            "description": "Pan artesanal de masa madre.",
            "phone": "+57 300 123 4567",
            "email": "hola@laespiga.test",
            "address": "Calle 10 #5-25, Bogotá",
            "facebook": "https://facebook.com/laespiga",
            "instagram": "https://instagram.com/laespiga",
            "whatsapp": "https://wa.me/573001234567",
        },
        headers={"X-CSRF-Token": client.cookies.get("csrf_token")},
    )
    assert response.status_code == 200, response.text
    updated = response_data(response)
    assert updated["business_name"] == "Panadería La Espiga"
    assert updated["phone"] == "+57 300 123 4567"
    assert updated["facebook"] == "https://facebook.com/laespiga"

    public = response_data(client.get("/api/public/settings"))
    assert public["business_name"] == "Panadería La Espiga"
    assert "Panadería La Espiga" in client.get("/").text


def test_settings_validation_errors(client):
    authenticated_client(client)

    empty_name = client.put(
        "/api/admin/settings",
        json={"business_name": " "},
        headers={"X-CSRF-Token": client.cookies.get("csrf_token")},
    )
    assert empty_name.status_code == 422
    assert "business_name" in empty_name.json()["error"]["details"]

    bad_email = client.put(
        "/api/admin/settings",
        json={"business_name": "Tienda", "email": "correo-invalido"},
        headers={"X-CSRF-Token": client.cookies.get("csrf_token")},
    )
    assert bad_email.status_code == 422
    assert "email" in bad_email.json()["error"]["details"]

    bad_url = client.put(
        "/api/admin/settings",
        json={"business_name": "Tienda", "instagram": "instagram.com/tienda"},
        headers={"X-CSRF-Token": client.cookies.get("csrf_token")},
    )
    assert bad_url.status_code == 422
    assert "instagram" in bad_url.json()["error"]["details"]


def test_upload_replace_and_delete_logo(client, png_bytes, jpg_bytes, app_settings):
    authenticated_client(client)

    uploaded = client.post(
        "/api/admin/settings/logo",
        files={"logo": ("logo.png", png_bytes, "image/png")},
        headers={"X-CSRF-Token": client.cookies.get("csrf_token")},
    )
    assert uploaded.status_code == 200, uploaded.text
    first_url = response_data(uploaded)["logo_url"]
    assert first_url.startswith("/media/logo/")
    first_file = app_settings.logo_dir / first_url.rsplit("/", 1)[-1]
    assert first_file.is_file()

    replaced = client.post(
        "/api/admin/settings/logo",
        files={"logo": ("logo.jpg", jpg_bytes, "image/jpeg")},
        headers={"X-CSRF-Token": client.cookies.get("csrf_token")},
    )
    assert replaced.status_code == 200
    second_url = response_data(replaced)["logo_url"]
    assert second_url != first_url
    assert not first_file.exists()

    page = client.get("/")
    assert second_url in page.text

    removed = client.delete(
        "/api/admin/settings/logo",
        headers={"X-CSRF-Token": client.cookies.get("csrf_token")},
    )
    assert removed.status_code == 200
    assert response_data(removed)["logo_url"] is None
    assert "/static/img/brand-mark.svg" in client.get("/").text


def test_invalid_logo_is_rejected(client):
    authenticated_client(client)
    response = client.post(
        "/api/admin/settings/logo",
        files={"logo": ("logo.txt", b"no es imagen", "text/plain")},
        headers={"X-CSRF-Token": client.cookies.get("csrf_token")},
    )
    assert response.status_code == 422


def test_logo_upload_requires_file(client):
    authenticated_client(client)
    response = client.post(
        "/api/admin/settings/logo",
        headers={"X-CSRF-Token": client.cookies.get("csrf_token")},
    )
    assert response.status_code == 422
