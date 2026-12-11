"""Pruebas de páginas públicas y datos de la tienda."""

from __future__ import annotations

from tests.conftest import (
    authenticated_client,
    create_category,
    create_product,
    response_data,
    setup_admin,
)


def test_home_page_and_api(client):
    page = client.get("/")
    assert page.status_code == 200
    assert "Tienda de Pan" in page.text
    assert 'lang="es"' in page.text

    data = response_data(client.get("/api/public/home"))
    assert data["store"]["business_name"] == "Tienda de Pan"
    assert data["categories"] == []
    assert data["featured_products"] == []
    assert data["product_count"] == 0


def test_home_api_lists_recent_active_products(client):
    authenticated_client(client)
    category = response_data(create_category(client, name="Panes"))
    response_data(
        create_product(client, category["id"], name="Pan reciente")
    )
    response_data(
        create_product(
            client, category["id"], name="Pan agotado", is_active=False
        )
    )

    data = response_data(client.get("/api/public/home"))
    names = [item["name"] for item in data["featured_products"]]
    assert names == ["Pan reciente"]
    assert data["categories"][0]["name"] == "Panes"
    assert data["product_count"] == 2


def test_catalog_page_and_categories_are_rendered(client):
    authenticated_client(client)
    response_data(
        create_category(client, name="Bollería", description="Hojaldres y dulces.")
    )

    page = client.get("/catalogo")
    assert page.status_code == 200
    assert "Bollería" in page.text
    assert 'id="catalog-grid"' in page.text
    assert 'id="category-chips"' in page.text

    categories_page = client.get("/categorias")
    assert categories_page.status_code == 200
    assert "Bollería" in categories_page.text
    assert "Hojaldres y dulces." in categories_page.text


def test_contact_page_renders_form(client):
    page = client.get("/contacto")
    assert page.status_code == 200
    assert 'id="contact-form"' in page.text
    assert 'name="website"' in page.text


def test_product_page_has_seo_and_share_data(client):
    authenticated_client(client)
    category = response_data(create_category(client, name="Panes"))
    product = response_data(
        create_product(
            client,
            category["id"],
            name="Pan de masa madre",
            description="Pan de masa madre con fermentación lenta.",
            price=9500,
        )
    )

    page = client.get(f"/producto/{product['slug']}")
    assert page.status_code == 200
    assert "Pan de masa madre" in page.text
    assert "fermentación lenta" in page.text
    assert "$9.500 COP" in page.text
    assert f'/producto/{product["slug"]}' in page.text
    assert 'og:type" content="product' in page.text
    assert 'rel="canonical"' in page.text


def test_product_page_shows_unavailable_state(client):
    authenticated_client(client)
    category = response_data(create_category(client, name="Panes"))
    product = response_data(
        create_product(client, category["id"], name="Pan agotado", is_active=False)
    )

    page = client.get(f"/producto/{product['slug']}")
    assert page.status_code == 200
    assert "No disponible" in page.text


def test_unknown_product_page_returns_404(client):
    page = client.get("/producto/no-existe")
    assert page.status_code == 404
    assert "Este pan se fue del horno" in page.text


def test_sitemap_and_robots(client):
    authenticated_client(client)
    category = response_data(create_category(client, name="Panes"))
    product = response_data(create_product(client, category["id"]))

    sitemap = client.get("/sitemap.xml")
    assert sitemap.status_code == 200
    assert "application/xml" in sitemap.headers["content-type"]
    assert f"/producto/{product['slug']}" in sitemap.text
    assert "?categoria=panes" in sitemap.text

    robots = client.get("/robots.txt")
    assert robots.status_code == 200
    assert "Disallow: /admin" in robots.text
    assert "Sitemap:" in robots.text


def test_public_categories_api_hides_inactive(client):
    authenticated_client(client)
    active = response_data(create_category(client, name="Activa"))
    inactive = response_data(
        create_category(client, name="Inactiva", is_active=False)
    )
    assert active["slug"] == "activa"
    assert inactive["is_active"] is False

    listing = response_data(client.get("/api/public/categories"))
    assert [item["name"] for item in listing] == ["Activa"]

    page = client.get("/categorias")
    assert "Activa" in page.text
    assert "Inactiva" not in page.text


def test_admin_entry_requires_setup_and_login(client):
    response = client.get("/admin", follow_redirects=False)
    assert response.status_code == 303
    assert response.headers["location"] == "/admin/configuracion-inicial"

    setup_admin(client)
    response = client.get("/admin", follow_redirects=False)
    assert response.status_code == 303
    assert response.headers["location"] == "/admin/iniciar-sesion"

    from tests.conftest import login_admin

    login_admin(client)
    response = client.get("/admin", follow_redirects=False)
    assert response.status_code == 303
    assert response.headers["location"] == "/admin/panel"

    panel = client.get("/admin/panel")
    assert panel.status_code == 200
    assert "Panel administrativo" in panel.text
    assert 'id="products-tbody"' in panel.text


def test_setup_page_redirects_when_already_configured(client):
    setup_admin(client)
    response = client.get("/admin/configuracion-inicial", follow_redirects=False)
    assert response.status_code == 303
    assert response.headers["location"] == "/admin/iniciar-sesion"
