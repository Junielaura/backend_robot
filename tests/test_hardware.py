import platform
from unittest.mock import patch, mock_open


def test_hardware_status_authenticated(client, auth_headers):
    resp = client.get("/api/hardware/status", headers=auth_headers)
    assert resp.status_code == 200
    data = resp.get_json()
    components = data["components"]
    names = [c["name"] for c in components]
    assert "opencv" in names
    assert "tflite" in names
    assert "websocket" in names
    assert "components" in data
    assert "allReady" in data
    assert "overall_status" in data


def test_hardware_status_unauthorized(client):
    resp = client.get("/api/hardware/status")
    assert resp.status_code == 401


def test_hardware_components_list(client, auth_headers):
    resp = client.get("/api/hardware/status", headers=auth_headers)
    data = resp.get_json()
    components = data["components"]
    assert isinstance(components, list)
    assert len(components) >= 3
    names = [c["name"] for c in components]
    assert "opencv" in names
    assert "tflite" in names
    assert "websocket" in names
    for c in components:
        assert "name" in c
        assert "label" in c
        assert "status" in c
        assert c["status"] in ("ok", "error", "checking")


def test_hardware_all_ready(client, auth_headers):
    resp = client.get("/api/hardware/status", headers=auth_headers)
    data = resp.get_json()
    assert "allReady" in data
    assert "overall_status" in data
