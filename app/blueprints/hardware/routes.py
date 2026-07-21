from flask import Blueprint, jsonify
from flask_jwt_extended import jwt_required
import os
import logging

logger = logging.getLogger(__name__)

hardware_bp = Blueprint("hardware", __name__)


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
    """État de tous les composants logiciels
    ---
    tags: [Hardware]
    responses:
      200:
        description: Status complet
    """
    opencv = _check_opencv()
    tflite = _check_tflite()
    ws = _check_websocket()

    all_components = {
        "opencv": opencv,
        "tflite": tflite,
        "websocket": ws,
    }

    STATUS_MAP = {"connected": "ok", "disconnected": "error", "checking": "checking", "error": "error"}

    sorted_statuses = sorted([c["status"] for c in all_components.values()], key=lambda s: STATUS_ORDER.get(s, 99))
    worst_status = sorted_statuses[-1] if sorted_statuses else "disconnected"
    all_ready = worst_status == "connected"

    logger.info("Software status: opencv=%s tflite=%s websocket=%s", opencv["status"], tflite["status"], ws["status"])

    COMPONENT_META = {
        "opencv": {"name": "opencv", "label": "OpenCV"},
        "tflite": {"name": "tflite", "label": "TensorFlow Lite"},
        "websocket": {"name": "websocket", "label": "WebSocket"},
    }

    components_list = []
    for key, data in all_components.items():
        meta = COMPONENT_META.get(key, {"name": key, "label": key})
        components_list.append({
            "name": meta["name"],
            "label": meta["label"],
            "status": STATUS_MAP.get(data["status"], "error"),
            "message": data.get("message", ""),
        })

    return jsonify({
        "components": components_list,
        "allReady": all_ready,
        "overall_status": worst_status,
    })
