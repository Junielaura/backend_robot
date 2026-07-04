import io
from unittest.mock import patch, MagicMock


def test_upload_image_no_file(client, auth_headers):
    resp = client.post("/api/images/upload", headers=auth_headers)
    assert resp.status_code == 400


def test_upload_image_no_diagnostic_id(client, auth_headers):
    data = {"file": (io.BytesIO(b"fake"), "test.jpg")}
    resp = client.post(
        "/api/images/upload",
        data=data,
        content_type="multipart/form-data",
        headers=auth_headers,
    )
    assert resp.status_code == 422


def test_upload_image_invalid_extension(client, auth_headers):
    data = {"file": (io.BytesIO(b"fake"), "test.exe"), "diagnostic_id": "1"}
    resp = client.post(
        "/api/images/upload",
        data=data,
        content_type="multipart/form-data",
        headers=auth_headers,
    )
    assert resp.status_code == 400


def test_get_image_not_found(client, auth_headers):
    resp = client.get("/api/images/9999", headers=auth_headers)
    assert resp.status_code == 404


def test_get_diagnostic_images_empty(client, auth_headers):
    resp = client.get("/api/images/diagnostic/9999", headers=auth_headers)
    assert resp.status_code == 200
    data = resp.get_json()
    assert data["images"] == []


def test_scan_original_not_found(client, auth_headers):
    resp = client.get("/api/images/scan/9999/original", headers=auth_headers)
    assert resp.status_code == 404


def test_scan_enhanced_not_found(client, auth_headers):
    resp = client.get("/api/images/scan/9999/enhanced", headers=auth_headers)
    assert resp.status_code == 404


def test_scan_thumbnail_not_found(client, auth_headers):
    resp = client.get("/api/images/scan/9999/thumbnail", headers=auth_headers)
    assert resp.status_code == 404


def test_upload_and_retrieve(client, auth_headers, app):
    create = client.post("/api/patients", json={
        "nom": "Image", "prenom": "Upload",
        "date_naissance": "1990-01-01",
    }, headers=auth_headers)
    patient_id = create.get_json()["id"]

    diag = client.post("/api/diagnostics", json={
        "patient_id": patient_id,
        "description": "Test image upload",
    }, headers=auth_headers)
    diagnostic_id = diag.get_json()["id"]

    import base64
    png_bytes = base64.b64decode("iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNk+M9QDwADhgGAWjR9awAAAABJRU5ErkJggg==")
    data = {
        "file": (io.BytesIO(png_bytes), "test.png"),
        "diagnostic_id": str(diagnostic_id),
    }
    resp = client.post(
        "/api/images/upload",
        data=data,
        content_type="multipart/form-data",
        headers=auth_headers,
    )
    assert resp.status_code == 201
    img_data = resp.get_json()
    assert img_data["diagnostic_id"] == diagnostic_id
    assert img_data["mime_type"] == "image/png"
    assert "id" in img_data
    assert "path" in img_data

    list_resp = client.get(f"/api/images/diagnostic/{diagnostic_id}", headers=auth_headers)
    assert list_resp.status_code == 200
    assert len(list_resp.get_json()["images"]) >= 1
