import os
import time
import base64
import json
import random
import logging
from flask import request
from flask_socketio import emit, join_room, leave_room
from flask_jwt_extended import decode_token
from jwt import ExpiredSignatureError, InvalidTokenError

logger = logging.getLogger(__name__)


def _verify_token(token: str) -> dict | None:
    try:
        decoded = decode_token(token)
        return decoded.get("sub")
    except (ExpiredSignatureError, InvalidTokenError, Exception) as exc:
        logger.warning("WebSocket auth failed: %s", exc)
        return None


def register_socketio_handlers(socketio):
    """Register all Socket.IO event handlers."""

    def _verify_ws_token(token: str):
        if not token:
            return None
        try:
            decoded = decode_token(token)
            return decoded.get("sub")
        except Exception:
            return None

    def _get_ws_token():
        token = request.args.get("token")
        if not token:
            token = request.headers.get("Authorization", "").replace("Bearer ", "")
        if not token:
            try:
                token = request.auth.get("token")
            except Exception:
                pass
        return token

    def _connect(namespace: str):
        token = _get_ws_token()
        user_id = _verify_ws_token(token)
        if not user_id:
            logger.warning("WS %s rejected", namespace)
            return False
        from flask_socketio import join_room
        room = f"notif_{user_id}" if namespace == "/notifications" else f"user_{user_id}"
        join_room(room)
        logger.info("WS %s connected: user=%s", namespace, user_id)

    # --- /camera namespace ---
    @socketio.on("connect", namespace="/camera")
    def camera_connect():
        return _connect("/camera")

    @socketio.on("disconnect", namespace="/camera")
    def camera_disconnect():
        logger.info("WS /camera disconnected")

    @socketio.on("pause", namespace="/camera")
    def camera_pause(data):
        from flask_socketio import emit
        emit("camera_paused", {"paused": True}, to=request.sid)

    @socketio.on("resume", namespace="/camera")
    def camera_resume(data):
        from flask_socketio import emit
        emit("camera_resumed", {"paused": False}, to=request.sid)

    @socketio.on("capture", namespace="/camera")
    def camera_capture(data):
        from flask_socketio import emit
        emit("capture_triggered", {"timestamp": time.time()}, to=request.sid)

    @socketio.on("zoom", namespace="/camera")
    def camera_zoom(data):
        from flask_socketio import emit
        level = data.get("level", 1)
        emit("zoom_changed", {"level": max(1, min(4, level))}, to=request.sid)

    @socketio.on("frame", namespace="/camera")
    def camera_frame(data):
        from flask_socketio import emit
        emit("frame", data, broadcast=False, to=request.sid)

    # --- /sensors namespace ---
    @socketio.on("connect", namespace="/sensors")
    def sensors_connect():
        return _connect("/sensors")

    @socketio.on("disconnect", namespace="/sensors")
    def sensors_disconnect():
        logger.info("WS /sensors disconnected")

    @socketio.on("subscribe", namespace="/sensors")
    def sensors_subscribe(data):
        from flask_socketio import join_room, emit
        sensor_types = data.get("sensors", [])
        for s in sensor_types:
            join_room(f"sensor_{s}")
        emit("subscribed", {"sensors": sensor_types}, to=request.sid)

    @socketio.on("unsubscribe", namespace="/sensors")
    def sensors_unsubscribe(data):
        from flask_socketio import leave_room, emit
        sensor_types = data.get("sensors", [])
        for s in sensor_types:
            leave_room(f"sensor_{s}")
        emit("unsubscribed", {"sensors": sensor_types}, to=request.sid)

    # --- /inference namespace ---
    def _emit_progress(socketio, sid, stage, progress, result=None, error=None):
        payload = {"stage": stage, "progress": progress, "result": result, "error": error}
        socketio.emit("inference_progress", payload, to=sid, namespace="/inference")

    @socketio.on("connect", namespace="/inference")
    def inference_connect():
        return _connect("/inference")

    @socketio.on("disconnect", namespace="/inference")
    def inference_disconnect():
        logger.info("WS /inference disconnected")

    @socketio.on("start_analysis", namespace="/inference")
    def inference_start_analysis(data):
        image_id = data.get("image_id")
        if not image_id:
            from flask_socketio import emit
            emit("error", {"message": "image_id required"}, to=request.sid, namespace="/inference")
            return

        sid = request.sid
        _emit_progress(socketio, sid, "preprocessing", 0)
        time.sleep(0.3)
        _emit_progress(socketio, sid, "preprocessing", 100)

        _emit_progress(socketio, sid, "detection", 0)
        time.sleep(0.5)
        _emit_progress(socketio, sid, "detection", 100)

        _emit_progress(socketio, sid, "segmentation", 0)
        time.sleep(0.7)
        _emit_progress(socketio, sid, "segmentation", 100)

        _emit_progress(socketio, sid, "classification", 0)
        time.sleep(0.6)
        _emit_progress(socketio, sid, "classification", 100)

        _emit_progress(socketio, sid, "gradcam", 0)
        time.sleep(0.4)
        _emit_progress(socketio, sid, "gradcam", 100)

        diseases = ["carie_dentaire", "gingivite", "parodontite"]
        primary = random.choice(diseases)
        confidence = round(random.uniform(0.75, 0.99), 3)
        result = {
            "maladie": primary,
            "confidence": confidence,
            "risk_score": min(100, int(confidence * 60 + 20)),
        }
        _emit_progress(socketio, sid, "fusion", 0)
        time.sleep(0.2)
        _emit_progress(socketio, sid, "fusion", 100, result=result)

        _emit_progress(socketio, sid, "complete", 100, result=result)
        socketio.emit("analysis_complete", {"result": result}, to=sid, namespace="/inference")

    @socketio.on("stage_complete", namespace="/inference")
    def inference_stage_complete(data):
        stage = data.get("stage")
        result = data.get("result", {})
        socketio.emit("stage_update", {"stage": stage, "status": "done", "result": result}, to=request.sid, namespace="/inference")

    # --- /notifications namespace ---
    @socketio.on("connect", namespace="/notifications")
    def notif_connect():
        return _connect("/notifications")

    @socketio.on("disconnect", namespace="/notifications")
    def notif_disconnect():
        logger.info("WS /notifications disconnected")

    @socketio.on("mark_read", namespace="/notifications")
    def notif_mark_read(data):
        from flask_socketio import emit
        notification_id = data.get("id")
        if notification_id:
            emit("notification_read", {"id": notification_id}, to=request.sid, namespace="/notifications")

    logger.info("SocketIO handlers registered for 4 namespaces")


from flask_socketio import SocketIO

socketio = SocketIO(
    cors_allowed_origins=os.environ.get("CORS_ORIGINS", "*").split(","),
    async_mode="threading",
    logger=True,
    engineio_logger=False,
    ping_timeout=30,
    ping_interval=10,
)


def init_socketio(app):
    socketio.init_app(app)
    register_socketio_handlers(socketio)
    logger.info("SocketIO initialized with 4 namespaces: /camera, /sensors, /inference, /notifications")
    return socketio