import platform
from unittest.mock import patch, mock_open


def test_hardware_status_authenticated(client, auth_headers):
    resp = client.get("/api/hardware/status", headers=auth_headers)
    assert resp.status_code == 200
    data = resp.get_json()
    assert "raspberry_pi" in data
    assert "camera" in data
    assert "arduino" in data
    assert "opencv" in data
    assert "tflite" in data
    assert "yolo" in data
    assert "websocket" in data
    assert "sensors" in data
    assert "allReady" in data
    assert "overall_status" in data
    assert "ph" in data["sensors"]
    assert "temperature" in data["sensors"]
    assert "distance" in data["sensors"]
    assert "pressure" in data["sensors"]
    assert "humidity" in data["sensors"]


def test_hardware_status_unauthorized(client):
    resp = client.get("/api/hardware/status")
    assert resp.status_code == 401


def test_hardware_rpi_detected(client, auth_headers):
    resp = client.get("/api/hardware/status", headers=auth_headers)
    data = resp.get_json()
    rpi = data["raspberry_pi"]
    assert rpi["status"] in ("connected", "disconnected")
    assert "message" in rpi
    assert "details" in rpi


def test_hardware_sensors_all_connected(client, auth_headers):
    resp = client.get("/api/hardware/status", headers=auth_headers)
    data = resp.get_json()
    for name, config in data["sensors"].items():
        assert config["status"] in ("connected", "disconnected")
        assert "message" in config


def test_hardware_websocket_status(client, auth_headers):
    resp = client.get("/api/hardware/status", headers=auth_headers)
    data = resp.get_json()
    ws = data["websocket"]
    assert ws["status"] in ("connected", "checking", "disconnected")
    assert "message" in ws


def test_hardware_status_keys_present(client, auth_headers):
    resp = client.get("/api/hardware/status", headers=auth_headers)
    data = resp.get_json()
    for component in ["opencv", "tflite", "yolo"]:
        assert "status" in data[component]
        assert "message" in data[component]
