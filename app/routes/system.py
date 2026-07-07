from flask import Blueprint, jsonify, request
from flask_jwt_extended import jwt_required, get_jwt_identity
from app.models.system_health import SystemHealthLog, SystemHealthCheck
from app.extensions import db
from datetime import datetime, timezone
from functools import wraps

system_bp = Blueprint("system", __name__)


def admin_required(fn):
    @wraps(fn)
    @jwt_required()
    def wrapper(*args, **kwargs):
        from app.extensions import db
        from app.models.patient import User
        user = User.query.get(get_jwt_identity())
        if not user or user.role != "admin":
            return jsonify({"error": "Admin access required"}), 403
        return fn(*args, **kwargs)
    return wrapper


@system_bp.route("/api/system/health", methods=["GET"])
@jwt_required()
def health_check():
    logs = SystemHealthCheck.run_all()
    overall = "healthy"
    for data in logs.values():
        if data["status"] == "error" or data["status"] == "critical":
            overall = "degraded"
            break
        elif data["status"] == "warning":
            overall = "warning"
    return jsonify({"status": overall, "components": logs})


@system_bp.route("/api/system/health/detail", methods=["GET"])
@jwt_required()
def health_detail():
    recent = SystemHealthLog.query.order_by(SystemHealthLog.checked_at.desc()).limit(60).all()
    return jsonify({"logs": [log.to_dict() for log in recent]})


@system_bp.route("/api/system/monitoring", methods=["GET"])
@admin_required
def monitoring_dashboard():
    page = request.args.get("page", 1, type=int)
    per_page = request.args.get("per_page", 20, type=int)
    component = request.args.get("component")
    status = request.args.get("status")

    query = SystemHealthLog.query
    if component:
        query = query.filter_by(component=component)
    if status:
        query = query.filter_by(status=status)
    query = query.order_by(SystemHealthLog.checked_at.desc())
    pagination = query.paginate(page=page, per_page=per_page, error_out=False)

    return jsonify({
        "logs": [log.to_dict() for log in pagination.items],
        "total": pagination.total,
        "page": page,
        "per_page": per_page,
    })


@system_bp.route("/api/system/cleanup", methods=["POST"])
@admin_required
def trigger_cleanup():
    cutoff = datetime.now(timezone.utc)
    from app.models.scan import ScanSession, ScanCapture
    from app.models.diagnostic import Diagnostic
    from app.models.patient import Patient
    thirty_days_ago = cutoff.replace(day=1) - __import__("datetime").timedelta(days=30)
    deleted_sessions = ScanSession.query.filter(
        ScanSession.created_at < thirty_days_ago,
        ScanSession.status == "completed"
    ).delete(synchronize_session=False)
    deleted_health = SystemHealthLog.query.filter(
        SystemHealthLog.checked_at < cutoff - __import__("datetime").timedelta(days=7)
    ).delete(synchronize_session=False)
    db.session.commit()
    return jsonify({
        "message": f"Cleanup completed: {deleted_sessions} old sessions, {deleted_health} old health logs",
        "deleted_sessions": deleted_sessions,
        "deleted_health_logs": deleted_health,
    })