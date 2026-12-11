"""Pruebas del formulario de contacto y su administración."""

from __future__ import annotations

from tests.conftest import authenticated_client, response_data, sync_csrf


def send_contact(
    client,
    *,
    name: str = "María Gómez",
    email: str = "maria@example.com",
    message: str = "Quisiera consultar por el pan de masa madre.",
    website: str = "",
):
    return client.post(
        "/api/public/contact",
        json={"name": name, "email": email, "message": message, "website": website},
        headers={"X-CSRF-Token": client.cookies.get("csrf_token")},
    )


def test_contact_message_is_stored(client):
    sync_csrf(client)
    response = send_contact(client)
    assert response.status_code == 201, response.text
    data = response_data(response)
    assert data["stored"] is True
    assert data["contact_message"]["name"] == "María Gómez"


def test_contact_honeypot_silently_discards(client):
    sync_csrf(client)
    response = send_contact(client, website="http://spam.example")
    assert response.status_code == 201
    data = response_data(response)
    assert data["stored"] is False
    assert "contact_message" not in data


def test_contact_validates_fields(client):
    sync_csrf(client)

    blank_name = send_contact(client, name=" ")
    assert blank_name.status_code == 422
    assert "name" in blank_name.json()["error"]["details"]

    invalid_email = send_contact(client, email="no-es-correo")
    assert invalid_email.status_code == 422
    assert "email" in invalid_email.json()["error"]["details"]

    short_message = send_contact(client, message="corto")
    assert short_message.status_code == 422
    assert "message" in short_message.json()["error"]["details"]


def test_contact_rejects_script_content(client):
    sync_csrf(client)
    response = send_contact(client, message="Hola <script>alert(1)</script> amigos")
    assert response.status_code == 422
    assert response.json()["error"]["code"] == "invalid_content"


def test_contact_rate_limit(client):
    sync_csrf(client)
    for index in range(3):
        response = send_contact(
            client, message=f"Mensaje número {index + 1} para la panadería."
        )
        assert response.status_code == 201

    blocked = send_contact(client, message="Mensaje adicional que debe bloquearse.")
    assert blocked.status_code == 429
    assert blocked.json()["error"]["code"] == "rate_limited"
    assert "retry_after_seconds" in blocked.json()["error"]["details"]


def test_admin_can_list_and_delete_messages(client):
    sync_csrf(client)
    assert send_contact(client).status_code == 201
    assert send_contact(client, name="Carlos", email="carlos@example.com").status_code == 201

    authenticated_client(client)
    listing = response_data(client.get("/api/admin/messages"))
    assert listing["total"] == 2
    assert listing["items"][0]["email"] == "carlos@example.com"

    message_id = listing["items"][0]["id"]
    deleted = client.delete(
        f"/api/admin/messages/{message_id}",
        headers={"X-CSRF-Token": client.cookies.get("csrf_token")},
    )
    assert deleted.status_code == 200

    remaining = response_data(client.get("/api/admin/messages"))
    assert remaining["total"] == 1

    missing = client.delete(
        f"/api/admin/messages/{message_id}",
        headers={"X-CSRF-Token": client.cookies.get("csrf_token")},
    )
    assert missing.status_code == 404


def test_dashboard_counts_messages_and_products(client):
    sync_csrf(client)
    send_contact(client)

    authenticated_client(client)
    from tests.conftest import create_category, create_product

    category = response_data(create_category(client, name="Panes"))
    response_data(create_product(client, category["id"]))

    dashboard = response_data(client.get("/api/admin/dashboard"))
    stats = dashboard["stats"]
    assert stats["total_products"] == 1
    assert stats["active_products"] == 1
    assert stats["inactive_products"] == 0
    assert stats["total_categories"] == 1
    assert stats["total_messages"] == 1
    assert stats["messages_this_week"] == 1
    assert len(dashboard["message_activity"]) == 7
    assert len(dashboard["recent_products"]) == 1
    assert len(dashboard["recent_messages"]) == 1
