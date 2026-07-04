from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required
import logging

logger = logging.getLogger(__name__)

quality_bp = Blueprint("quality", __name__)


@quality_bp.route("/analyze", methods=["POST"])
@jwt_required()
def analyze_quality():
    """Analyser la qualité d'une image
    ---
    tags: [Quality]
    parameters:
      - in: body
        name: body
        required: true
        schema:
          type: object
          properties:
            image:
              type: string
              description: Base64 encoded image
    responses:
      200:
        description: Rapport de qualité
    """
    data = request.get_json() or {}
    image_b64 = data.get("image")
    if not image_b64:
        return jsonify({"error": "image (base64) required"}), 422

    import base64
    try:
        image_bytes = base64.b64decode(image_b64)
    except Exception:
        return jsonify({"error": "Invalid base64 image"}), 422

    from app.ai.quality import analyze_quality, enhance_image
    report = analyze_quality(image_bytes)

    return jsonify({
        "overall_score": report.overall_score,
        "criteria": {
            "blur": report.blur,
            "brightness": report.brightness,
            "contrast": report.contrast,
            "noise": report.noise,
            "motion_blur": report.motion_blur,
            "glare": report.glare,
            "framing": report.framing,
            "teeth_visibility": report.teeth_visibility,
            "gum_visibility": report.gum_visibility,
            "saliva_excess": report.saliva_excess,
        },
        "is_acceptable": report.overall_score >= 60,
        "is_good": report.overall_score >= 80,
    })


@quality_bp.route("/enhance", methods=["POST"])
@jwt_required()
def enhance():
    """Améliorer une image
    ---
    tags: [Quality]
    responses:
      200:
        description: Image améliorée (base64)
    """
    data = request.get_json() or {}
    image_b64 = data.get("image")
    if not image_b64:
        return jsonify({"error": "image (base64) required"}), 422

    import base64
    try:
        image_bytes = base64.b64decode(image_b64)
    except Exception:
        return jsonify({"error": "Invalid base64 image"}), 422

    from app.ai.quality import enhance_image
    enhanced = enhance_image(image_bytes)
    enhanced_b64 = base64.b64encode(enhanced).decode("utf-8")

    return jsonify({
        "image": enhanced_b64,
        "format": "jpeg",
    })
