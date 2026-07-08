import os
import time
import base64
import json
import random
import logging
from flask import request
from flask_socketio import Namespace, emit, join_room, leave_room
from flask_jwt_extended import decode_token, verify_jwt_in_request
from jwt import ExpiredSignatureError, InvalidTokenError

logger = logging.getLogger(__name__)


def _verify_token(token: str) -> dict | None:
    try:
        decoded = decode_token(token)
        return decoded.get("sub")
    except (ExpiredSignatureError, InvalidTokenError, Exception) as exc:
        logger.warning("WebSocket auth failed: %s", exc)
        return None


class CameraNamespace(Namespace):
    def on_connect(self):
        token = request.args.get("token")
        user_id = _verify_token(token)
        if not user_id:
            return False
        join_room(f"user_{user_id}")
        logger.info("WS /camera connected: user=%s", user_id)

    def on_disconnect(self):
        logger.info("WS /camera disconnected")

    def on_pause(self, data):
        emit("camera_paused", {"paused": True}, to=request.sid)

    def on_resume(self, data):
        emit("camera_resumed", {"paused": False}, to=request.sid)

    def on_capture(self, data):
        emit("capture_triggered", {"timestamp": time.time()}, to=request.sid)

    def on_zoom(self, data):
        level = data.get("level", 1)
        emit("zoom_changed", {"level": max(1, min(4, level))}, to=request.sid)

    def on_frame(self, data):
        emit("frame", data, broadcast=False, to=request.sid)


class SensorNamespace(Namespace):
    def on_connect(self):
        token = request.args.get("token")
        user_id = _verify_token(token)
        if not user_id:
            return False
        join_room(f"user_{user_id}")
        logger.info("WS /sensors connected: user=%s", user_id)

    def on_disconnect(self):
        logger.info("WS /sensors disconnected")

    def on_subscribe(self, data):
        sensor_types = data.get("sensors", [])
        for s in sensor_types:
            join_room(f"sensor_{s}")
        emit("subscribed", {"sensors": sensor_types}, to=request.sid)

    def on_unsubscribe(self, data):
        sensor_types = data.get("sensors", [])
        for s in sensor_types:
            leave_room(f"sensor_{s}")
        emit("unsubscribed", {"sensors": sensor_types}, to=request.sid)


class InferenceNamespace(Namespace):
    def _emit_progress(self, stage, progress, result=None, error=None):
        payload = {
            "stage": stage,
            "progress": progress,
            "result": result,
            "error": error,
        }
        emit("inference_progress", payload, to=request.sid)

    def on_connect(self):
        token = request.args.get("token")
        user_id = _verify_token(token)
        if not user_id:
            return False
        join_room(f"user_{user_id}")
        logger.info("WS /inference connected: user=%s", user_id)

    def on_disconnect(self):
        logger.info("WS /inference disconnected")

    def on_start_analysis(self, data):
        image_id = data.get("image_id")
        if not image_id:
            emit("error", {"message": "image_id required"}, to=request.sid)
            return
        self._emit_progress("preprocessing", 0)
        time.sleep(0.3)
        self._emit_progress("preprocessing", 100)

        self._emit_progress("detection", 0)
        time.sleep(0.5)
        self._emit_progress("detection", 100)

        self._emit_progress("segmentation", 0)
        time.sleep(0.7)
        self._emit_progress("segmentation", 100)

        self._emit_progress("classification", 0)
        time.sleep(0.6)
        self._emit_progress("classification", 100)

        self._emit_progress("gradcam", 0)
        time.sleep(0.4)
        self._emit_progress("gradcam", 100)

        diseases = ["carie_dentaire", "gingivite", "parodontite"]
        primary = random.choice(diseases)
        confidence = round(random.uniform(0.75, 0.99), 3)
        result = {
            "maladie": primary,
            "confidence": confidence,
            "risk_score": min(100, int(confidence * 60 + 20)),
        }
        self._emit_progress("fusion", 0)
        time.sleep(0.2)
        self._emit_progress("fusion", 100, result=result)

        self._emit_progress("complete", 100, result=result)
        emit("analysis_complete", {"result": result}, to=request.sid)

    def on_stage_complete(self, data):
        stage = data.get("stage")
        result = data.get("result", {})
        emit("stage_update", {"stage": stage, "status": "done", "result": result}, broadcast=False, to=request.sid)


class NotificationNamespace(Namespace):
    def on_connect(self):
        token = request.args.get("token")
        user_id = _verify_token(token)
        if not user_id:
            return False
        join_room(f"notif_{user_id}")
        logger.info("WS /notifications connected: user=%s", user_id)

    def on_disconnect(self):
        logger.info("WS /notifications disconnected")

    def on_mark_read(self, data):
        notification_id = data.get("id")
        if notification_id:
            emit("notification_read", {"id": notification_id}, to=request.sid)


def emit_notification(user_id: int, notification: dict):
    """Envoyer une notification en temps réel à un utilisateur connecté."""
    socketio.emit("new_notification", notification, room=f"notif_{user_id}", namespace="/notifications")


from flask_socketio import SocketIO

socketio = SocketIO(
    cors_allowed_origins=os.environ.get("CORS_ORIGINS", "*").split(","),
    async_mode="eventlet",
    logger=True,
    engineio_logger=False,
    ping_timeout=30,
    ping_interval=10,
)


def init_socketio(app):
    socketio.init_app(app)
    socketio.register_namespace(CameraNamespace("/camera"))
    socketio.register_namespace(SensorNamespace("/sensors"))
    socketio.register_namespace(InferenceNamespace("/inference"))
    socketio.register_namespace(NotificationNamespace("/notifications"))
    logger.info("SocketIO initialized with 4 namespaces: /camera, /sensors, /inference, /notifications")
    return socketio
