"""Pruebas de creación, descarga y restauración de respaldos."""

from __future__ import annotations

import json
import zipfile

from tests.conftest import (
    authenticated_client,
    create_category,
    create_product,
    response_data,
)

CSRF = "X-CSRF-Token"


def csrf_header(client):
    return {CSRF: client.cookies.get("csrf_token")}


def create_backup(client):
    response = client.post("/api/admin/backups", headers=csrf_header(client))
    assert response.status_code == 201, response.text
    return response_data(response)


def test_backup_contains_database_manifest_and_images(
    client, png_bytes, app_settings
):
    authenticated_client(client)
    category = response_data(
        create_category(client, name="Panes", image=png_bytes)
    )
    product = response_data(
        create_product(client, category["id"], image=png_bytes)
    )

    backup = create_backup(client)
    filename = backup["filename"]
    assert filename.startswith("respaldo_")
    assert filename.endswith(".zip")
    assert backup["download_url"].endswith("/download")

    path = app_settings.backups_dir / filename
    assert path.is_file()

    with zipfile.ZipFile(path) as archive:
        names = set(archive.namelist())
        assert "manifest.json" in names
        assert "database/tienda.db" in names
        assert f"storage/productos/{product['image_path'].split('/', 1)[1]}" in names
        assert f"storage/categorias/{category['image_path'].split('/', 1)[1]}" in names
        manifest = json.loads(archive.read("manifest.json"))
        assert manifest["format"] == "tienda-pan-backup"
        assert manifest["format_version"] == 1


def test_list_and_download_backup(client, app_settings):
    authenticated_client(client)
    backup = create_backup(client)

    listing = response_data(client.get("/api/admin/backups"))
    names = [item["filename"] for item in listing["items"]]
    assert backup["filename"] in names

    download = client.get(f"/api/admin/backups/{backup['filename']}/download")
    assert download.status_code == 200
    assert download.headers["content-type"] == "application/zip"
    assert download.content == (
        app_settings.backups_dir / backup["filename"]
    ).read_bytes()


def test_restore_local_backup_recovers_previous_state(client, png_bytes, app_settings):
    authenticated_client(client)
    original = response_data(create_category(client, name="Original"))
    product = response_data(
        create_product(client, original["id"], image=png_bytes)
    )
    backup = create_backup(client)
    image_file = app_settings.storage_dir / product["image_path"]
    assert image_file.is_file()

    temporary = response_data(create_category(client, name="Temporal"))
    assert temporary["id"] != original["id"]

    response = client.post(
        f"/api/admin/backups/{backup['filename']}/restore",
        headers=csrf_header(client),
    )
    assert response.status_code == 200, response.text
    result = response_data(response)
    assert result["safety_backup"]
    assert result["manifest_created_at"]

    categories = response_data(client.get("/api/admin/categories"))
    names = [item["name"] for item in categories]
    assert names == ["Original"]

    products = response_data(client.get("/api/admin/products"))
    assert products["total"] == 1
    assert image_file.is_file()

    backup_names = [
        item["filename"]
        for item in response_data(client.get("/api/admin/backups"))["items"]
    ]
    assert result["safety_backup"] in backup_names


def test_restore_from_uploaded_backup(client):
    authenticated_client(client)
    response_data(create_category(client, name="Base"))
    backup = create_backup(client)
    settings = client.app.state.settings
    data = (settings.backups_dir / backup["filename"]).read_bytes()

    response_data(create_category(client, name="Agregada después"))

    response = client.post(
        "/api/admin/backups/restore-upload",
        files={"file": ("respaldo.zip", data, "application/zip")},
        headers=csrf_header(client),
    )
    assert response.status_code == 200, response.text

    names = [
        item["name"]
        for item in response_data(client.get("/api/admin/categories"))
    ]
    assert names == ["Base"]


def test_invalid_uploads_are_rejected(client):
    authenticated_client(client)

    not_zip = client.post(
        "/api/admin/backups/restore-upload",
        files={"file": ("respaldo.zip", b"no es un zip", "application/zip")},
        headers=csrf_header(client),
    )
    assert not_zip.status_code == 422
    assert not_zip.json()["error"]["code"] == "validation_error"

    import io
    import zipfile

    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w") as archive:
        archive.writestr("otro.txt", "contenido")
    no_manifest = client.post(
        "/api/admin/backups/restore-upload",
        files={"file": ("respaldo.zip", buffer.getvalue(), "application/zip")},
        headers=csrf_header(client),
    )
    assert no_manifest.status_code == 422

    invalid_name = client.get("/api/admin/backups/invalido.zip/download")
    assert invalid_name.status_code == 422


def test_invalid_backup_does_not_modify_current_store(client):
    authenticated_client(client)
    response_data(create_category(client, name="Actual"))

    import io
    import zipfile

    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w") as archive:
        archive.writestr("manifest.json", '{"format": "otra-tienda"}')
        archive.writestr("database/tienda.db", b"contenido invalido")

    response = client.post(
        "/api/admin/backups/restore-upload",
        files={"file": ("respaldo.zip", buffer.getvalue(), "application/zip")},
        headers=csrf_header(client),
    )
    assert response.status_code == 422

    names = [
        item["name"]
        for item in response_data(client.get("/api/admin/categories"))
    ]
    assert names == ["Actual"]
    settings = response_data(client.get("/api/admin/settings"))
    assert settings["business_name"] == "Tienda de Pan"


def test_delete_backup(client, app_settings):
    authenticated_client(client)
    backup = create_backup(client)
    path = app_settings.backups_dir / backup["filename"]
    assert path.is_file()

    response = client.delete(
        f"/api/admin/backups/{backup['filename']}", headers=csrf_header(client)
    )
    assert response.status_code == 200
    assert not path.exists()

    missing = client.delete(
        f"/api/admin/backups/{backup['filename']}", headers=csrf_header(client)
    )
    assert missing.status_code == 404
