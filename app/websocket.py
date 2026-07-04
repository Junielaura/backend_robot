import os
import time
import base64
import json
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
        emit("analysis_started", {"image_id": image_id, "timestamp": time.time()}, to=request.sid)

    def on_stage_complete(self, data):
        stage = data.get("stage")
        result = data.get("result", {})
        emit("stage_update", {"stage": stage, "status": "done", "result": result}, broadcast=False, to=request.sid)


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
    logger.info("SocketIO initialized with 3 namespaces: /camera, /sensors, /inference")
    return socketio
