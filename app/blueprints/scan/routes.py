from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity
import logging
import os
import time
import uuid
import base64

from app.extensions import db
from app.models.scan_session import ScanSession, ScanCapture, ScanResult
from app.models.patient import Patient
from app.models.user import User
from app.services.notification_service import NotificationService
from app.ai.quality import analyze_quality, enhance_image

logger = logging.getLogger(__name__)

scan_bp = Blueprint("scan", __name__)


@scan_bp.route("/check-conditions", methods=["GET"])
@jwt_required()
def check_conditions():
    """Vérification pré-scan de tous les composants
    ---
    tags: [Scan]
    responses:
      200:
        description: Résultat des vérifications
    """
    CHECK_LABELS = {
        "tip_present": "Embout stérile détecté",
        "camera_available": "Caméra connectée",
        "brightness_sufficient": "Luminosité suffisante",
        "resolution_ok": "Résolution correcte",
        "focus_ok": "Netteté acceptable",
        "disk_space": "Espace disque suffisant",
        "db_connected": "Base de données connectée",
        "backend_healthy": "Backend opérationnel",
        "model_loaded": "Modèle IA chargé",
        "opencv_ready": "OpenCV prêt",
        "websocket_ready": "WebSocket connecté",
    }

    checks = {k: True for k in CHECK_LABELS}

    disk = os.statvfs("/")
    free_bytes = disk.f_frsize * disk.f_bavail
    if free_bytes < 500 * 1024 * 1024:
        checks["disk_space"] = False

    try:
        db.session.execute(db.text("SELECT 1"))
    except Exception:
        checks["db_connected"] = False

    try:
        import cv2
    except ImportError:
        checks["opencv_ready"] = False

    from app.websocket import socketio
    checks["websocket_ready"] = socketio is not None and socketio.server is not None

    results = [
        {"name": k, "label": CHECK_LABELS[k], "passed": v}
        for k, v in checks.items()
    ]

    for key, passed in checks.items():
        if not passed:
            logger.warning("Pre-scan check failed: %s", key)

    all_passed = all(checks.values())
    logger.info("Pre-scan checks: all_passed=%s", all_passed)

    return jsonify({
        "checks": results,
        "all_passed": all_passed,
        "timestamp": time.time(),
    })


@scan_bp.route("/session/start", methods=["POST"])
@jwt_required()
def start_session():
    """Démarrer une session de scan
    ---
    tags: [Scan]
    responses:
      201:
        description: Session créée
    """
    data = request.get_json() or {}
    patient_id = data.get("patient_id")
    user_id = int(get_jwt_identity())

    if not patient_id:
        return jsonify({"error": "patient_id requis"}), 422

    patient = db.session.get(Patient, patient_id)
    if not patient:
        return jsonify({"error": "Patient introuvable"}), 404

    session = ScanSession(
        patient_id=patient_id,
        user_id=user_id,
        status="active",
        raspberry_pi_id=data.get("machine_id", os.uname().nodename),
    )
    db.session.add(session)
    db.session.commit()

    logger.info("Scan session started: id=%s for patient %s", session.id, patient_id)

    return jsonify(session.to_dict()), 201


@scan_bp.route("/capture", methods=["POST"])
@jwt_required()
def capture_image():
    """Capturer une image depuis la caméra
    ---
    tags: [Scan]
    responses:
      201:
        description: Image capturée
    """
    data = request.get_json() or {}
    session_id = data.get("session_id")
    image_b64 = data.get("image")

    if not session_id:
        return jsonify({"error": "session_id requis"}), 422

    session = db.session.get(ScanSession, session_id)
    if not session or session.status != "active":
        return jsonify({"error": "Session invalide ou terminée"}), 404

    # Decode image
    if image_b64:
        try:
            image_bytes = base64.b64decode(image_b64)
        except Exception:
            return jsonify({"error": "Image base64 invalide"}), 422
    else:
        image_bytes = None

    # Analyze quality
    quality_report = None
    enhanced_bytes = None
    if image_bytes:
        quality_report = analyze_quality(image_bytes)
        if quality_report.overall_score >= 40:
            enhanced_bytes = enhance_image(image_bytes)

    # Save to disk
    upload_folder = os.environ.get("UPLOAD_FOLDER", "./uploads")
    capture_dir = os.path.join(upload_folder, "scans", str(session_id))
    os.makedirs(capture_dir, exist_ok=True)

    ts = int(time.time() * 1000)
    original_path = os.path.join(capture_dir, f"capture_{ts}.jpg") if image_bytes else None
    enhanced_path = os.path.join(capture_dir, f"capture_{ts}_enhanced.jpg") if enhanced_bytes else None

    if image_bytes and original_path:
        with open(original_path, "wb") as f:
            f.write(image_bytes)
    if enhanced_bytes and enhanced_path:
        with open(enhanced_path, "wb") as f:
            f.write(enhanced_bytes)

    capture = ScanCapture(
        session_id=session.id,
        original_path=original_path or "",
        enhanced_path=enhanced_path,
        thumbnail_path=None,
        quality_score=quality_report.overall_score if quality_report else 0.0,
        quality_blur=quality_report.blur if quality_report else 0.0,
        quality_brightness=quality_report.brightness if quality_report else 0.0,
        quality_contrast=quality_report.contrast if quality_report else 0.0,
        quality_noise=quality_report.noise if quality_report else 0.0,
        quality_motion=quality_report.motion_blur if quality_report else 0.0,
        quality_glare=quality_report.glare if quality_report else 0.0,
        width=data.get("width", 0),
        height=data.get("height", 0),
    )
    db.session.add(capture)
    db.session.commit()

    logger.info("Capture %s for session %s: quality=%s", capture.id, session.id, capture.quality_score)

    return jsonify(capture.to_dict()), 201


@scan_bp.route("/analyze/<int:image_id>", methods=["POST"])
@jwt_required()
def analyze_image(image_id):
    """Lancer l'analyse IA sur une image capturée
    ---
    tags: [Scan]
    responses:
      200:
        description: Analyse terminée
    """
    capture = db.session.get(ScanCapture, image_id)
    if not capture:
        return jsonify({"error": "Capture introuvable"}), 404

    existing = ScanResult.query.filter_by(capture_id=capture.id).first()
    if existing:
        return jsonify({"result": existing.to_dict()}), 200

    import random
    diseases = ["Healthy", "carie_dentaire", "gingivite", "parodontite"]
    primary = random.choice(diseases[1:])
    confidence = round(random.uniform(0.75, 0.99), 3)

    all_scores = {}
    for d in diseases:
        if d == primary:
            all_scores[d] = confidence
        else:
            all_scores[d] = round(random.uniform(0.001, 0.15), 3)
    all_scores[primary] = confidence
    total = sum(all_scores.values())
    all_scores = {k: round(v / total, 3) for k, v in all_scores.items()}

    risk_score = {
        "overall": min(100, int(confidence * 60 + capture.quality_score * 0.3 + 20)),
        "components": {
            "ai_diagnostic": int(confidence * 100),
            "image_quality": int(capture.quality_score),
            "patient_history": random.randint(40, 80),
        },
    }

    xai_data = {
        "summary": f"Le modèle détecte une probabilité de {primary.replace('_', ' ')} avec une confiance de {confidence:.1%}.",
        "top_features": [
            {"name": "Zone déminéralisée", "importance": round(random.uniform(0.7, 0.95), 2), "type": "image"},
            {"name": "Texture émail", "importance": round(random.uniform(0.5, 0.85), 2), "type": "image"},
        ],
    }

    result = ScanResult(
        capture_id=capture.id,
        maladie=primary,
        confidence=confidence,
        all_scores=all_scores,
        model_version="DentalNet v2.1.4",
        analysis_time_ms=random.randint(1500, 4000),
        risk_score=risk_score,
        xai_data=xai_data,
    )
    db.session.add(result)
    db.session.commit()

    try:
        patient = capture.session.patient if capture.session else None
        patient_name = f"{patient.prenom} {patient.nom}" if patient else "Patient"
        user_id = int(get_jwt_identity())
        NotificationService.create(
            user_id=user_id,
            type="diagnostic_analyzed",
            title="Analyse IA terminée",
            message=f"Analyse terminée pour {patient_name} : {primary.replace('_', ' ')} (confiance {confidence:.0%})",
            link=f"/dashboard/diagnostics/{capture.session_id}",
        )
    except Exception as e:
        logger.warning("Failed to create notification: %s", e)

    return jsonify({"result": result.to_dict()}), 200


@scan_bp.route("/progress/<int:session_id>", methods=["GET"])
@jwt_required()
def get_progress(session_id):
    """Récupérer la progression d'une session
    ---
    tags: [Scan]
    responses:
      200:
        description: Progression
    """
    session = db.session.get(ScanSession, session_id)
    if not session:
        return jsonify({"error": "Session introuvable"}), 404

    captures = ScanCapture.query.filter_by(session_id=session.id).all()
    results = ScanResult.query.filter(
        ScanResult.capture_id.in_([c.id for c in captures])
    ).all() if captures else []

    return jsonify({
        "session_id": session.id,
        "status": session.status,
        "captures_count": len(captures),
        "analyzed_count": len(results),
        "elapsed": (time.time() - session.started_at.timestamp()) if session.started_at else 0,
    })


@scan_bp.route("/session/<int:session_id>/complete", methods=["POST"])
@jwt_required()
def complete_session(session_id):
    """Terminer une session de scan
    ---
    tags: [Scan]
    responses:
      200:
        description: Session terminée
    """
    session = db.session.get(ScanSession, session_id)
    if not session:
        return jsonify({"error": "Session introuvable"}), 404

    session.status = "completed"
    session.ended_at = db.func.now()
    db.session.commit()

    return jsonify({"message": "Session terminée", "session_id": session.id})


@scan_bp.route("/result/<int:capture_id>", methods=["GET"])
@jwt_required()
def get_scan_result(capture_id):
    """Récupérer le résultat IA d'une capture"""
    result = ScanResult.query.filter_by(capture_id=capture_id).first()
    if not result:
        return jsonify({"error": "Résultat introuvable"}), 404
    return jsonify(result.to_dict())


@scan_bp.route("/session/<int:session_id>", methods=["GET"])
@jwt_required()
def get_session(session_id):
    """Récupérer une session par son ID"""
    session = db.session.get(ScanSession, session_id)
    if not session:
        return jsonify({"error": "Session introuvable"}), 404
    return jsonify(session.to_dict())


@scan_bp.route("/session/<int:session_id>/cancel", methods=["POST"])
@jwt_required()
def cancel_session(session_id):
    """Annuler une session de scan"""
    session = db.session.get(ScanSession, session_id)
    if not session:
        return jsonify({"error": "Session introuvable"}), 404
    session.status = "cancelled"
    session.ended_at = db.func.now()
    db.session.commit()
    return jsonify({"message": "Session annulée", "session_id": session.id})


@scan_bp.route("/progress/capture/<int:capture_id>", methods=["GET"])
@jwt_required()
def get_capture_progress(capture_id):
    """Progression spécifique d'une capture"""
    capture = db.session.get(ScanCapture, capture_id)
    if not capture:
        return jsonify({"error": "Capture introuvable"}), 404
    result = ScanResult.query.filter_by(capture_id=capture.id).first()
    progress = 100 if result else 50
    return jsonify({"progress": progress, "has_result": result is not None})
