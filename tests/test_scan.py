import io
import json
from unittest.mock import patch
from app.models.scan_session import ScanSession, ScanCapture


def test_check_conditions(client, auth_headers):
    resp = client.get("/api/scan/check-conditions", headers=auth_headers)
    assert resp.status_code == 200
    data = resp.get_json()
    assert "checks" in data
    assert isinstance(data["checks"], list)
    assert "all_passed" in data
    names = {c["name"] for c in data["checks"]}
    assert "db_connected" in names
    assert "backend_healthy" in names
    assert "model_loaded" in names
    assert "tip_present" in names


def test_check_conditions_unauthorized(client):
    resp = client.get("/api/scan/check-conditions")
    assert resp.status_code == 401


def test_start_session(client, dentiste_auth_headers):
    create = client.post("/api/patients", json={
        "nom": "Scan", "prenom": "Test",
        "date_naissance": "1995-03-10",
    }, headers=dentiste_auth_headers)
    patient_id = create.get_json()["id"]

    resp = client.post("/api/scan/session/start", json={
        "patient_id": patient_id,
    }, headers=dentiste_auth_headers)
    assert resp.status_code == 201
    data = resp.get_json()
    assert "session_id" in data
    assert data["session_id"] is not None


def test_start_session_missing_patient_id(client, dentiste_auth_headers):
    resp = client.post("/api/scan/session/start", json={}, headers=dentiste_auth_headers)
    assert resp.status_code == 422
    assert "patient_id requis" in resp.get_json()["error"]


def test_start_session_invalid_patient(client, dentiste_auth_headers):
    resp = client.post("/api/scan/session/start", json={
        "patient_id": 9999,
    }, headers=dentiste_auth_headers)
    assert resp.status_code == 404
    assert "Patient introuvable" in resp.get_json()["error"]


def test_capture_image(client, dentiste_auth_headers, app):
    create = client.post("/api/patients", json={
        "nom": "Capture", "prenom": "Test",
        "date_naissance": "2000-01-01",
    }, headers=dentiste_auth_headers)
    patient_id = create.get_json()["id"]

    session = client.post("/api/scan/session/start", json={
        "patient_id": patient_id,
    }, headers=dentiste_auth_headers)
    session_id = session.get_json()["session_id"]

    import base64
    dummy_jpeg = base64.b64encode(PLACEHOLDER_JPEG).decode("utf-8")

    resp = client.post("/api/scan/capture", json={
        "session_id": session_id,
        "image": dummy_jpeg,
        "width": 640,
        "height": 480,
    }, headers=dentiste_auth_headers)
    assert resp.status_code == 201
    data = resp.get_json()
    assert data["session_id"] == session_id
    assert data["quality_score"] >= 0
    assert data["width"] == 640


def test_capture_image_no_session(client, dentiste_auth_headers):
    resp = client.post("/api/scan/capture", json={
        "session_id": 9999,
        "image": "",
    }, headers=dentiste_auth_headers)
    assert resp.status_code == 404
    assert "Session invalide" in resp.get_json()["error"]


def test_analyze_image(client, dentiste_auth_headers):
    create = client.post("/api/patients", json={
        "nom": "Analyze", "prenom": "Test",
        "date_naissance": "1990-06-15",
    }, headers=dentiste_auth_headers)
    patient_id = create.get_json()["id"]

    session = client.post("/api/scan/session/start", json={
        "patient_id": patient_id,
    }, headers=dentiste_auth_headers)
    session_id = session.get_json()["session_id"]

    import base64
    dummy_jpeg = base64.b64encode(PLACEHOLDER_JPEG).decode("utf-8")
    capture = client.post("/api/scan/capture", json={
        "session_id": session_id,
        "image": dummy_jpeg,
    }, headers=dentiste_auth_headers)
    capture_id = capture.get_json()["id"]

    resp = client.post(f"/api/scan/analyze/{capture_id}", json={}, headers=dentiste_auth_headers)
    assert resp.status_code == 200
    data = resp.get_json()
    assert "result" in data
    fusion = data["result"]["fusion"]
    assert fusion["maladie"] in ["carie_dentaire", "gingivite", "parodontite", "Healthy"]
    assert 0 < fusion["confidence"] <= 1.0
    assert "risk_score" in fusion
    assert "xai" in data["result"]


def test_analyze_image_not_found(client, dentiste_auth_headers):
    resp = client.post("/api/scan/analyze/9999", json={}, headers=dentiste_auth_headers)
    assert resp.status_code == 404


def test_analyze_image_idempotent(client, dentiste_auth_headers):
    create = client.post("/api/patients", json={
        "nom": "Idempotent", "prenom": "Scan",
        "date_naissance": "1985-01-01",
    }, headers=dentiste_auth_headers)
    patient_id = create.get_json()["id"]

    session = client.post("/api/scan/session/start", json={
        "patient_id": patient_id,
    }, headers=dentiste_auth_headers)
    session_id = session.get_json()["session_id"]

    import base64
    dummy_jpeg = base64.b64encode(PLACEHOLDER_JPEG).decode("utf-8")
    capture = client.post("/api/scan/capture", json={
        "session_id": session_id, "image": dummy_jpeg,
    }, headers=dentiste_auth_headers)
    capture_id = capture.get_json()["id"]

    r1 = client.post(f"/api/scan/analyze/{capture_id}", json={}, headers=dentiste_auth_headers)
    r2 = client.post(f"/api/scan/analyze/{capture_id}", json={}, headers=dentiste_auth_headers)
    assert r1.get_json()["result"]["fusion"]["maladie"] == r2.get_json()["result"]["fusion"]["maladie"]
    assert r1.get_json()["result"]["fusion"]["confidence"] == r2.get_json()["result"]["fusion"]["confidence"]


def test_get_progress(client, dentiste_auth_headers):
    create = client.post("/api/patients", json={
        "nom": "Progress", "prenom": "Scan",
        "date_naissance": "1992-02-20",
    }, headers=dentiste_auth_headers)
    patient_id = create.get_json()["id"]

    session = client.post("/api/scan/session/start", json={
        "patient_id": patient_id,
    }, headers=dentiste_auth_headers)
    session_id = session.get_json()["session_id"]

    resp = client.get(f"/api/scan/progress/{session_id}", headers=dentiste_auth_headers)
    assert resp.status_code == 200
    data = resp.get_json()
    assert data["session_id"] == session_id
    assert data["captures_count"] >= 0
    assert data["analyzed_count"] >= 0


def test_get_progress_not_found(client, dentiste_auth_headers):
    resp = client.get("/api/scan/progress/9999", headers=dentiste_auth_headers)
    assert resp.status_code == 404


def test_complete_session(client, dentiste_auth_headers):
    create = client.post("/api/patients", json={
        "nom": "Complete", "prenom": "Scan",
        "date_naissance": "1988-11-11",
    }, headers=dentiste_auth_headers)
    patient_id = create.get_json()["id"]

    session = client.post("/api/scan/session/start", json={
        "patient_id": patient_id,
    }, headers=dentiste_auth_headers)
    session_id = session.get_json()["session_id"]

    resp = client.post(f"/api/scan/session/{session_id}/complete", json={}, headers=dentiste_auth_headers)
    assert resp.status_code == 200
    data = resp.get_json()
    assert data["message"] == "Session terminée"
    assert data["session_id"] == session_id


PLACEHOLDER_JPEG = (
    b"\xff\xd8\xff\xe0\x00\x10JFIF\x00\x01\x01\x00\x00\x01\x00\x01\x00\x00"
    b"\xff\xdb\x00C\x00\x08\x06\x06\x07\x06\x05\x08\x07\x07\x07\t\t\x08\n\x0c\x14\r\x0c\x0b\x0b\x0c\x19\x12\x13\x0f"
    b"\x14\x1d\x1a\x1f\x1e\x1d\x1a\x1c\x1c $.' \",#\x1c\x1c(7),01444\x1f'9=82<.342"
    b"\xff\xc0\x00\x0b\x08\x00\x01\x00\x01\x01\x01\x11\x00\xff\xc4\x00\x1f\x00\x00\x01\x05\x01\x01\x01\x01\x01\x01"
    b"\x00\x00\x00\x00\x00\x00\x00\x01\x02\x03\x04\x05\x06\x07\x08\t\n\x0b\xff\xc4\x00\xb5\x10\x00\x02\x01\x03\x03"
    b"\x02\x04\x03\x05\x05\x04\x04\x00\x00\x00\x00\x00\x00\x01\x02\x03\x11\x04\x12!1\x05\x06\x13\"aQ\x07aq\x14"
    b"\x81\x91\xa1\x08#B\xb1\xc1\x15R\xd1\xf0$3br\x82\t\n\x16\x17\x18\x19\x1a%&'()*456789:CDEFGHIJSTUVWXYZ"
    b"cdefghijstuvwxyz\x83\x84\x85\x86\x87\x88\x89\x8a\x92\x93\x94\x95\x96\x97\x98\x99\x9a\xa2\xa3\xa4\xa5\xa6\xa7"
    b"\xa8\xa9\xaa\xb2\xb3\xb4\xb5\xb6\xb7\xb8\xb9\xba\xc2\xc3\xc4\xc5\xc6\xc7\xc8\xc9\xca\xd2\xd3\xd4\xd5\xd6\xd7"
    b"\xd8\xd9\xda\xe1\xe2\xe3\xe4\xe5\xe6\xe7\xe8\xe9\xea\xf1\xf2\xf3\xf4\xf5\xf6\xf7\xf8\xf9\xfa\xff\xc4\x00\x1f"
    b"\x01\x01\x01\x01\x01\x01\x01\x01\x01\x01\x00\x00\x00\x00\x00\x00\x01\x02\x03\x04\x05\x06\x07\x08\t\n\x0b\xff"
    b"\xc4\x00\xb5\x11\x00\x02\x01\x02\x04\x04\x03\x04\x07\x05\x04\x04\x00\x01\x02w\x00\x01\x02\x03\x11\x04\x05!1"
    b"\x06\x12AQ\x07aq\x13\"2\x81\x08\x14B\x91\xa1\xb1\xc1\t#3R\xf0\x15br\x82\n\x16$4\x17\x18\x19\x1a%&'()*"
    b"456789:CDEFGHIJSTUVWXYZcdefghijstuvwxyz\x83\x84\x85\x86\x87\x88\x89\x8a\x92\x93\x94\x95\x96\x97\x98\x99\x9a"
    b"\xa2\xa3\xa4\xa5\xa6\xa7\xa8\xa9\xaa\xb2\xb3\xb4\xb5\xb6\xb7\xb8\xb9\xba\xc2\xc3\xc4\xc5\xc6\xc7\xc8\xc9\xca"
    b"\xd2\xd3\xd4\xd5\xd6\xd7\xd8\xd9\xda\xe2\xe3\xe4\xe5\xe6\xe7\xe8\xe9\xea\xf2\xf3\xf4\xf5\xf6\xf7\xf8\xf9\xfa"
    b"\xff\xda\x00\x08\x01\x01\x00\x00?\x00\x02\x1f\xff\xd9"
)
