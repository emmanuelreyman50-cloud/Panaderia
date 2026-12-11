"""Pruebas de categorías en la API administrativa."""

from __future__ import annotations

from tests.conftest import (
    authenticated_client,
    create_category,
    create_product,
    response_data,
)


def test_create_category_with_image(client, png_bytes, app_settings):
    authenticated_client(client)

    response = create_category(
        client,
        name="Bollería",
        description="Croissants, mogollas y más.",
        image=png_bytes,
    )
    assert response.status_code == 201, response.text
    category = response_data(response)
    assert category["name"] == "Bollería"
    assert category["slug"] == "bolleria"
    assert category["is_active"] is True
    assert category["image_path"].startswith("categorias/")
    assert category["image_url"].startswith("/media/categorias/")
    assert (app_settings.storage_dir / category["image_path"]).is_file()


def test_create_category_normalizes_and_generates_unique_slugs(client):
    authenticated_client(client)

    first = response_data(create_category(client, name="Panes dulces"))
    second = response_data(create_category(client, name="Panes-dulces"))
    assert first["slug"] == "panes-dulces"
    assert second["slug"] == "panes-dulces-2"


def test_duplicate_category_name_is_rejected(client):
    authenticated_client(client)
    response_data(create_category(client, name="Tortas"))

    response = create_category(client, name="tortas")
    assert response.status_code == 409
    body = response.json()
    assert body["error"]["code"] == "category_name_taken"
    assert "name" in body["error"]["details"]


def test_category_requires_name(client):
    authenticated_client(client)
    response = create_category(client, name=" ")
    assert response.status_code == 422
    assert "name" in response.json()["error"]["details"]


def test_update_category_changes_data_and_slug(client):
    authenticated_client(client)
    category = response_data(create_category(client, name="Panadería"))

    response = client.put(
        f"/api/admin/categories/{category['id']}",
        data={
            "name": "Panadería artesanal",
            "description": "Masa madre y horno de leña.",
            "is_active": "true",
        },
        headers={"X-CSRF-Token": client.cookies.get("csrf_token")},
    )
    assert response.status_code == 200, response.text
    updated = response_data(response)
    assert updated["name"] == "Panadería artesanal"
    assert updated["slug"] == "panaderia-artesanal"


def test_toggle_category_status(client):
    authenticated_client(client)
    category = response_data(create_category(client, name="Temporada"))

    response = client.patch(
        f"/api/admin/categories/{category['id']}/status",
        json={"is_active": False},
        headers={"X-CSRF-Token": client.cookies.get("csrf_token")},
    )
    assert response.status_code == 200
    assert response_data(response)["is_active"] is False


def test_category_with_products_cannot_be_deleted(client):
    authenticated_client(client)
    category = response_data(create_category(client, name="Panes"))
    response_data(create_product(client, category["id"]))

    response = client.delete(
        f"/api/admin/categories/{category['id']}",
        headers={"X-CSRF-Token": client.cookies.get("csrf_token")},
    )
    assert response.status_code == 409
    assert response.json()["error"]["code"] == "category_in_use"

    listing = response_data(client.get("/api/admin/categories"))
    assert len(listing) == 1


def test_delete_category_removes_image(client, png_bytes, app_settings):
    authenticated_client(client)
    category = response_data(
        create_category(client, name="Temporal", image=png_bytes)
    )
    image_file = app_settings.storage_dir / category["image_path"]
    assert image_file.is_file()

    response = client.delete(
        f"/api/admin/categories/{category['id']}",
        headers={"X-CSRF-Token": client.cookies.get("csrf_token")},
    )
    assert response.status_code == 200
    assert not image_file.exists()
    assert response_data(client.get("/api/admin/categories")) == []


def test_replace_and_remove_category_image(client, png_bytes, jpg_bytes, app_settings):
    authenticated_client(client)
    category = response_data(
        create_category(client, name="Dulces", image=png_bytes)
    )
    first_file = app_settings.storage_dir / category["image_path"]

    replaced = client.post(
        f"/api/admin/categories/{category['id']}/image",
        files={"image": ("nueva.jpg", jpg_bytes, "image/jpeg")},
        headers={"X-CSRF-Token": client.cookies.get("csrf_token")},
    )
    assert replaced.status_code == 200, replaced.text
    new_path = response_data(replaced)["image_path"]
    assert new_path != category["image_path"]
    assert not first_file.exists()
    assert (app_settings.storage_dir / new_path).is_file()

    removed = client.delete(
        f"/api/admin/categories/{category['id']}/image",
        headers={"X-CSRF-Token": client.cookies.get("csrf_token")},
    )
    assert removed.status_code == 200
    assert response_data(removed)["image_url"] is None
    assert not (app_settings.storage_dir / new_path).exists()


def test_invalid_category_image_is_rejected(client):
    authenticated_client(client)
    response = create_category(
        client,
        name="Inválidas",
        image=b"esto no es una imagen",
        image_name="archivo.txt",
        image_type="text/plain",
    )
    assert response.status_code == 422


def test_missing_category_returns_404(client):
    authenticated_client(client)
    response = client.get("/api/admin/categories/9999")
    assert response.status_code == 404
    assert response.json()["error"]["code"] == "not_found"
