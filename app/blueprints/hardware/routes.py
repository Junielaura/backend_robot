from flask import Blueprint, jsonify
from flask_jwt_extended import jwt_required
import platform
import subprocess
import os
import logging

logger = logging.getLogger(__name__)

hardware_bp = Blueprint("hardware", __name__)


def _check_raspberry_pi() -> dict:
    try:
        with open("/proc/device-tree/model", "r") as f:
            model = f.read().strip("\x00")
        is_rpi = "Raspberry Pi" in model
    except FileNotFoundError:
        model = platform.machine()
        is_rpi = False

    return {
        "status": "connected" if is_rpi else "disconnected",
        "message": model if is_rpi else "Raspberry Pi non détecté",
        "details": {
            "hostname": os.uname().nodename,
            "kernel": os.uname().release,
            "arch": platform.machine(),
        },
    }


def _check_camera() -> dict:
    try:
        result = subprocess.run(
            ["v4l2-ctl", "--list-devices"],
            capture_output=True, text=True, timeout=5,
        )
        devices = result.stdout.strip()
        has_camera = "video" in devices.lower()
        return {
            "status": "connected" if has_camera else "disconnected",
            "message": "Caméra AZDENT détectée" if has_camera else "Aucune caméra trouvée",
            "details": {"devices": devices.split("\n")[:3]} if has_camera else {},
        }
    except (FileNotFoundError, subprocess.TimeoutExpired) as e:
        return {
            "status": "disconnected",
            "message": f"Erreur : {str(e)[:100]}",
        }


def _check_arduino() -> dict:
    import glob
    ports = glob.glob("/dev/ttyACM*") + glob.glob("/dev/ttyUSB*")
    return {
        "status": "connected" if ports else "disconnected",
        "message": f"Port : {ports[0]}" if ports else "Arduino non détecté",
        "details": {"ports": ports} if ports else {},
    }


def _check_sensors() -> dict:
    sensors = {}
    for name, env_var, default in [
        ("ph", "PH_SENSOR", True),
        ("temperature", "TEMP_SENSOR", True),
        ("distance", "DISTANCE_SENSOR", True),
        ("pressure", "PRESSURE_SENSOR", True),
        ("humidity", "HUMIDITY_SENSOR", True),
    ]:
        connected = os.environ.get(env_var, "1") == "1"
        sensors[name] = {
            "status": "connected" if connected else "disconnected",
            "message": "Actif" if connected else "Non configuré",
        }
    return sensors


def _check_opencv() -> dict:
    try:
        import cv2
        version = cv2.__version__
        return {
            "status": "connected",
            "message": f"OpenCV {version}",
            "details": {"version": version},
        }
    except ImportError:
        return {"status": "disconnected", "message": "OpenCV non installé"}


def _check_tflite() -> dict:
    try:
        import tflite_runtime.interpreter as tflite
        return {
            "status": "connected",
            "message": "TFLite Runtime disponible",
            "details": {"backend": "tflite_runtime"},
        }
    except ImportError:
        pass
    try:
        import tensorflow as tf
        return {
            "status": "connected",
            "message": f"TensorFlow {tf.__version__}",
            "details": {"backend": "tensorflow", "version": tf.__version__},
        }
    except ImportError:
        return {"status": "disconnected", "message": "TensorFlow/TFLite non installé"}


def _check_yolo() -> dict:
    try:
        from ultralytics import YOLO
        return {
            "status": "connected",
            "message": "YOLOv8 disponible",
            "details": {"framework": "ultralytics"},
        }
    except ImportError:
        import os as _os
        model_path = _os.path.join(_os.path.dirname(__file__), "..", "..", "model", "yolov8n-seg.pt")
        has_checkpoint = _os.path.exists(model_path)
        found = "yolov8" if has_checkpoint else "non trouvé"
        return {
            "status": "checking" if has_checkpoint else "disconnected",
            "message": f"YOLO : {found}",
            "details": {"checkpoint_found": has_checkpoint},
        }


def _check_websocket() -> dict:
    try:
        from app.websocket import socketio
        ready = socketio is not None and socketio.server is not None
        return {
            "status": "connected" if ready else "checking",
            "message": "WebSocket prêt" if ready else "WebSocket en initialisation",
            "details": {"ready": ready},
        }
    except Exception as e:
        return {"status": "disconnected", "message": f"WebSocket: {str(e)[:50]}"}


STATUS_ORDER = {"connected": 0, "checking": 1, "disconnected": 2, "error": 3}


@hardware_bp.route("/status", methods=["GET"])
@jwt_required()
def get_hardware_status():
    """État de tous les composants matériels et logiciels
    ---
    tags: [Hardware]
    responses:
      200:
        description: Status complet
    """
    rpi = _check_raspberry_pi()
    camera = _check_camera()
    arduino = _check_arduino()
    sensors = _check_sensors()
    opencv = _check_opencv()
    tflite = _check_tflite()
    yolo = _check_yolo()
    ws = _check_websocket()

    all_components = {
        "raspberry_pi": rpi,
        "camera": camera,
        "arduino": arduino,
        "opencv": opencv,
        "tflite": tflite,
        "yolo": yolo,
        "websocket": ws,
    }

    def _status_weight(s):
        return STATUS_ORDER.get(s["status"], 99)

    sorted_statuses = sorted([c["status"] for c in all_components.values()], key=lambda s: STATUS_ORDER.get(s, 99))

    worst_status = sorted_statuses[-1] if sorted_statuses else "disconnected"
    all_ready = worst_status == "connected"

    logger.info(
        "Hardware status: rpi=%s camera=%s opencv=%s tflite=%s yolo=%s",
        rpi["status"], camera["status"], opencv["status"], tflite["status"], yolo["status"],
    )

    COMPONENT_META = {
        "raspberry_pi": {"name": "raspberry_pi", "label": "Raspberry Pi"},
        "camera": {"name": "camera", "label": "Caméra"},
        "arduino": {"name": "arduino", "label": "Arduino"},
        "opencv": {"name": "opencv", "label": "OpenCV"},
        "tflite": {"name": "tflite", "label": "TensorFlow Lite"},
        "yolo": {"name": "yolo", "label": "YOLOv8"},
        "websocket": {"name": "websocket", "label": "WebSocket"},
    }

    components_list = []
    for key, data in all_components.items():
        meta = COMPONENT_META.get(key, {"name": key, "label": key})
        components_list.append({
            "name": meta["name"],
            "label": meta["label"],
            "status": data["status"],
            "message": data.get("message", ""),
        })
    for sensor_key, sensor_data in sensors.items():
        components_list.append({
            "name": sensor_key,
            "label": f"Capteur {sensor_key}",
            "status": sensor_data["status"],
            "message": sensor_data.get("message", ""),
        })

    return jsonify({
        "components": components_list,
        "allReady": all_ready,
        "overall_status": worst_status,
    })
