"""Pruebas de productos en las API pública y administrativa."""

from __future__ import annotations

from tests.conftest import (
    authenticated_client,
    create_category,
    create_product,
    response_data,
)


def test_create_product_with_image(client, png_bytes, app_settings):
    authenticated_client(client)
    category = response_data(create_category(client, name="Panes de mesa"))

    response = create_product(
        client,
        category["id"],
        name="Pan campesino",
        price=8500,
        image=png_bytes,
    )
    assert response.status_code == 201, response.text
    product = response_data(response)
    assert product["name"] == "Pan campesino"
    assert product["slug"] == "pan-campesino"
    assert product["price_cop"] == 8500
    assert product["price_formatted"] == "$8.500 COP"
    assert product["category"]["name"] == "Panes de mesa"
    assert product["is_active"] is True
    assert product["image_path"].startswith("productos/")
    assert (app_settings.storage_dir / product["image_path"]).is_file()


def test_product_slug_is_unique(client):
    authenticated_client(client)
    category = response_data(create_category(client, name="Panes"))

    first = response_data(create_product(client, category["id"], name="Pan de queso"))
    second = response_data(
        create_product(client, category["id"], name="Pan de queso", price=9000)
    )
    assert first["slug"] == "pan-de-queso"
    assert second["slug"] == "pan-de-queso-2"


def test_product_validation_errors_map_to_fields(client):
    authenticated_client(client)
    category = response_data(create_category(client, name="Panes"))

    negative = create_product(client, category["id"], price=-1)
    assert negative.status_code == 422
    assert "price" in negative.json()["error"]["details"]

    short = create_product(client, category["id"], description="corto")
    assert short.status_code == 422
    assert "description" in short.json()["error"]["details"]

    missing_category = client.post(
        "/api/admin/products",
        data={
            "name": "Pan sin categoría",
            "description": "Descripción suficientemente larga.",
            "price": "5000",
            "category_id": "9999",
            "is_active": "true",
        },
        headers={"X-CSRF-Token": client.cookies.get("csrf_token")},
    )
    assert missing_category.status_code == 422
    assert "category_id" in missing_category.json()["error"]["details"]


def test_update_product_and_remove_image(client, png_bytes, app_settings):
    authenticated_client(client)
    first = response_data(create_category(client, name="Panes"))
    second = response_data(create_category(client, name="Dulces"))
    product = response_data(
        create_product(client, first["id"], name="Pan blanco", image=png_bytes)
    )
    image_file = app_settings.storage_dir / product["image_path"]

    response = client.put(
        f"/api/admin/products/{product['id']}",
        data={
            "name": "Pan integral",
            "description": "Pan integral con semillas de girasol y avena.",
            "price": "12000",
            "category_id": str(second["id"]),
            "is_active": "false",
            "remove_image": "true",
        },
        headers={"X-CSRF-Token": client.cookies.get("csrf_token")},
    )
    assert response.status_code == 200, response.text
    updated = response_data(response)
    assert updated["name"] == "Pan integral"
    assert updated["slug"] == "pan-integral"
    assert updated["price_cop"] == 12000
    assert updated["category"]["id"] == second["id"]
    assert updated["is_active"] is False
    assert updated["image_url"] is None
    assert not image_file.exists()


def test_toggle_product_status(client):
    authenticated_client(client)
    category = response_data(create_category(client, name="Panes"))
    product = response_data(create_product(client, category["id"]))

    response = client.patch(
        f"/api/admin/products/{product['id']}/status",
        json={"is_active": False},
        headers={"X-CSRF-Token": client.cookies.get("csrf_token")},
    )
    assert response.status_code == 200
    assert response_data(response)["is_active"] is False

    unavailable = response_data(
        client.get(f"/api/public/products/{product['slug']}")
    )
    assert unavailable["is_available"] is False


def test_replace_and_delete_product_image(client, png_bytes, jpg_bytes, app_settings):
    authenticated_client(client)
    category = response_data(create_category(client, name="Panes"))
    product = response_data(
        create_product(client, category["id"], image=png_bytes)
    )
    first_file = app_settings.storage_dir / product["image_path"]

    replaced = client.post(
        f"/api/admin/products/{product['id']}/image",
        files={"image": ("nuevo.jpg", jpg_bytes, "image/jpeg")},
        headers={"X-CSRF-Token": client.cookies.get("csrf_token")},
    )
    assert replaced.status_code == 200, replaced.text
    new_path = response_data(replaced)["image_path"]
    assert not first_file.exists()
    assert (app_settings.storage_dir / new_path).is_file()

    removed = client.delete(
        f"/api/admin/products/{product['id']}/image",
        headers={"X-CSRF-Token": client.cookies.get("csrf_token")},
    )
    assert removed.status_code == 200
    assert response_data(removed)["image_url"] is None
    assert not (app_settings.storage_dir / new_path).exists()


def test_delete_product_removes_image(client, png_bytes, app_settings):
    authenticated_client(client)
    category = response_data(create_category(client, name="Panes"))
    product = response_data(
        create_product(client, category["id"], image=png_bytes)
    )
    image_file = app_settings.storage_dir / product["image_path"]
    assert image_file.is_file()

    response = client.delete(
        f"/api/admin/products/{product['id']}",
        headers={"X-CSRF-Token": client.cookies.get("csrf_token")},
    )
    assert response.status_code == 200
    assert not image_file.exists()

    listing = response_data(client.get("/api/admin/products"))
    assert listing["total"] == 0


def test_public_products_pagination_search_and_filter(client):
    authenticated_client(client)
    panes = response_data(create_category(client, name="Panes"))
    dulces = response_data(create_category(client, name="Dulces"))

    for index in range(1, 11):
        response_data(
            create_product(
                client,
                panes["id"],
                name=f"Pan artesanal {index:02d}",
                description=f"Pan de masa madre número {index} con corteza crujiente.",
                price=5000 + index,
            )
        )
    response_data(
        create_product(
            client,
            dulces["id"],
            name="Croissant de mantequilla",
            description="Hojaldre de mantequilla horneado cada mañana.",
            price=6500,
        )
    )

    first_page = response_data(
        client.get("/api/public/products", params={"page": 1, "page_size": 6})
    )
    assert first_page["total"] == 11
    assert first_page["total_pages"] == 2
    assert len(first_page["items"]) == 6
    assert first_page["has_next"] is True
    assert first_page["has_prev"] is False

    second_page = response_data(
        client.get("/api/public/products", params={"page": 2, "page_size": 6})
    )
    assert len(second_page["items"]) == 5
    assert second_page["has_prev"] is True
    assert second_page["has_next"] is False

    searched = response_data(
        client.get("/api/public/products", params={"search": "masa madre"})
    )
    assert searched["total"] == 10
    assert all("masa madre" in item["description"] for item in searched["items"])

    by_name = response_data(
        client.get("/api/public/products", params={"search": "croissant"})
    )
    assert by_name["total"] == 1
    assert by_name["items"][0]["name"] == "Croissant de mantequilla"

    filtered = response_data(
        client.get("/api/public/products", params={"category": "dulces"})
    )
    assert filtered["total"] == 1
    assert filtered["items"][0]["category"]["slug"] == "dulces"

    empty = response_data(
        client.get("/api/public/products", params={"search": "inexistente"})
    )
    assert empty["total"] == 0
    assert empty["items"] == []


def test_admin_product_filters(client):
    authenticated_client(client)
    panes = response_data(create_category(client, name="Panes"))
    dulces = response_data(create_category(client, name="Dulces"))
    response_data(create_product(client, panes["id"], name="Pan activo"))
    response_data(
        create_product(client, dulces["id"], name="Pan inactivo", is_active=False)
    )

    inactive = response_data(
        client.get("/api/admin/products", params={"status": "inactive"})
    )
    assert inactive["total"] == 1
    assert inactive["items"][0]["name"] == "Pan inactivo"

    by_category = response_data(
        client.get(
            "/api/admin/products", params={"category_id": panes["id"]}
        )
    )
    assert by_category["total"] == 1
    assert by_category["items"][0]["name"] == "Pan activo"

    by_search = response_data(
        client.get("/api/admin/products", params={"search": "inactivo"})
    )
    assert by_search["total"] == 1


def test_missing_product_returns_404(client):
    authenticated_client(client)
    assert client.get("/api/admin/products/9999").status_code == 404
    assert client.get("/api/public/products/no-existe").status_code == 404
