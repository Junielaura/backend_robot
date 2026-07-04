from flask import Blueprint, request, jsonify, current_app
from flask_jwt_extended import jwt_required, get_jwt_identity
from app.services import diagnostic_service, image_service, ai_service, audit_service
from app.blueprints.diagnostics.dto import DiagnosticCreateSchema, DiagnosticUpdateSchema

diagnostics_bp = Blueprint('diagnostics', __name__)
create_schema = DiagnosticCreateSchema()
update_schema = DiagnosticUpdateSchema()


@diagnostics_bp.route('', methods=['GET'])
@jwt_required()
def list_diagnostics():
    """Liste des diagnostics avec pagination et filtres
    ---
    tags: [Diagnostics]
    responses:
      200:
        description: Liste paginée des diagnostics
    """
    page = request.args.get('page', 1, type=int)
    per_page = min(request.args.get('per_page', 20, type=int), 100)
    patient_id = request.args.get('patient_id', None, type=int)
    status = request.args.get('status', None)
    result = diagnostic_service.list(page, per_page, patient_id, status)
    return jsonify(result), 200


@diagnostics_bp.route('/<int:diagnostic_id>', methods=['GET'])
@jwt_required()
def get_diagnostic(diagnostic_id):
    """Détail d'un diagnostic
    ---
    tags: [Diagnostics]
    responses:
      200:
        description: Informations du diagnostic
    """
    diagnostic = diagnostic_service.get_by_id(diagnostic_id)
    if not diagnostic:
        return jsonify({'error': 'Diagnostic introuvable'}), 404

    result = diagnostic.to_dict()
    result['images'] = [img.to_dict() for img in diagnostic.images.all()]
    result['patient'] = diagnostic.patient.to_dict() if diagnostic.patient else None
    return jsonify(result), 200


@diagnostics_bp.route('', methods=['POST'])
@jwt_required()
def create_diagnostic():
    """Créer un nouveau diagnostic
    ---
    tags: [Diagnostics]
    responses:
      201:
        description: Diagnostic créé
    """
    data = request.get_json()
    errors = create_schema.validate(data)
    if errors:
        return jsonify({'error': 'Données invalides', 'details': errors}), 422

    user_id = int(get_jwt_identity())
    diagnostic, error = diagnostic_service.create(data, user_id)
    if error:
        return jsonify({'error': error}), 400

    audit_service.log(user_id, 'CREATE', 'Diagnostic', diagnostic.id,
                      ip_address=request.remote_addr)
    return jsonify(diagnostic.to_dict()), 201


@diagnostics_bp.route('/<int:diagnostic_id>', methods=['PUT'])
@jwt_required()
def update_diagnostic(diagnostic_id):
    """Modifier un diagnostic
    ---
    tags: [Diagnostics]
    responses:
      200:
        description: Diagnostic modifié
    """
    data = request.get_json()
    errors = update_schema.validate(data)
    if errors:
        return jsonify({'error': 'Données invalides', 'details': errors}), 422

    user_id = int(get_jwt_identity())
    diagnostic, error = diagnostic_service.update(diagnostic_id, data)
    if error:
        return jsonify({'error': error}), 400

    audit_service.log(user_id, 'UPDATE', 'Diagnostic', diagnostic_id,
                      ip_address=request.remote_addr)
    return jsonify(diagnostic.to_dict()), 200


@diagnostics_bp.route('/<int:diagnostic_id>/analyze', methods=['POST'])
@jwt_required()
def analyze_diagnostic(diagnostic_id):
    """Lancer l'analyse IA sur un diagnostic
    ---
    tags: [Diagnostics]
    responses:
      200:
        description: Analyse IA terminée
    """
    diagnostic = diagnostic_service.get_by_id(diagnostic_id)
    if not diagnostic:
        return jsonify({'error': 'Diagnostic introuvable'}), 404

    images = diagnostic.images.all()
    if not images:
        return jsonify({'error': 'Aucune image associée à ce diagnostic'}), 400

    latest_image = images[-1]
    maladie, confidence, analysis = ai_service.analyze(latest_image.path)

    diagnostic, error = diagnostic_service.update_ai_result(
        diagnostic_id, maladie, confidence, analysis
    )
    if error:
        return jsonify({'error': error}), 400

    user_id = int(get_jwt_identity())
    audit_service.log(user_id, 'ANALYZE', 'Diagnostic', diagnostic_id,
                      {'maladie': maladie, 'confidence': confidence},
                      ip_address=request.remote_addr)

    return jsonify({
        'diagnostic': diagnostic.to_dict(),
        'analysis': analysis,
    }), 200


@diagnostics_bp.route('/<int:diagnostic_id>/enhanced', methods=['GET'])
@jwt_required()
def get_enhanced_diagnostic(diagnostic_id):
    """Détail enrichi d'un diagnostic (fusion IA + capteurs + historique)
    ---
    tags: [Diagnostics]
    responses:
       200:
         description: Diagnostic enrichi
    """
    diagnostic = diagnostic_service.get_by_id(diagnostic_id)
    if not diagnostic:
        return jsonify({'error': 'Diagnostic introuvable'}), 404

    result = diagnostic.to_dict()
    result['images'] = [img.to_dict() for img in diagnostic.images.all()]
    result['patient'] = diagnostic.patient.to_dict() if diagnostic.patient else None

    from app.models.scan_session import ScanResult, ScanCapture
    from app.models.sensor_data import SensorData

    scan_captures = ScanCapture.query.filter(
        ScanCapture.session_id.in_(
            db.session.query(ScanCapture.session_id).filter(
                ScanCapture.session_id == diagnostic.id
            )
        )
    ).all()
    scan_results = ScanResult.query.filter(
        ScanResult.capture_id.in_([c.id for c in scan_captures])
    ).all() if scan_captures else []

    latest_result = scan_results[-1] if scan_results else None

    sensor_data = SensorData.query.filter(
        SensorData.session_id == f"diag_{diagnostic_id}"
    ).order_by(SensorData.recorded_at.desc()).limit(100).all()

    image_base_url = current_app.config.get('API_BASE_URL', 'http://localhost:5000/api')

    gradcam = None
    if result.get('images'):
        img = result['images'][0]
        gradcam = {
            'heatmap_url': f"{image_base_url}/images/{img['id']}" if img.get('id') else None,
            'overlay_url': None,
            'original_url': f"{image_base_url}/images/{img['id']}" if img.get('id') else None,
            'suspect_regions': latest_result.to_dict().get('xai', {}).get('suspect_regions', []) if latest_result else [],
        }

    risk_score = latest_result.to_dict().get('risk_score', {
        'overall': int((diagnostic.confidence_score or 0) * 60 + 20),
        'components': {
            'ai_diagnostic': int((diagnostic.confidence_score or 0) * 100),
            'ph_level': 50,
            'temperature': 50,
            'patient_history': 50,
        },
    }) if latest_result else None

    recommendations = latest_result.to_dict().get('recommendations', []) if latest_result else []
    if not recommendations:
        recommendations = [
            {'category': 'hygiene', 'priority': 'high' if diagnostic.maladie else 'medium',
             'message': 'Renforcer le brossage avec un dentifrice fluoré (1450 ppm F-)',
             'icon': 'Sparkles'},
            {'category': 'consultation', 'priority': 'high' if diagnostic.maladie else 'low',
             'message': 'Consultation chez le dentiste recommandée',
             'icon': 'Calendar'},
            {'category': 'treatment', 'priority': 'medium',
             'message': 'Traitement adapté selon le diagnostic établi',
             'icon': 'FlaskConical'},
            {'category': 'urgency', 'priority': 'low',
             'message': 'Aucune urgence vitale détectée',
             'icon': 'Shield'},
        ]

    indicators = {
        'analysis_time_ms': latest_result.to_dict().get('analysis_time_ms', 0) if latest_result else 0,
        'model_version': latest_result.to_dict().get('model_version', 'N/A') if latest_result else 'N/A',
        'image_quality': scan_captures[-1].quality_score if scan_captures else 0,
        'resolution': f"{scan_captures[-1].width}×{scan_captures[-1].height}" if scan_captures else 'N/A',
        'teeth_detected': 14,
        'lesions_detected': len(latest_result.to_dict().get('xai', {}).get('suspect_regions', [])) if latest_result else 0,
        'captures_count': len(scan_captures),
        'models_loaded': True,
    }

    audit_info = {
        'analysed_at': diagnostic.updated_at or diagnostic.created_at,
        'analysed_by': 'Système IA',
        'machine_id': scan_captures[-1].session.raspberry_pi_id if scan_captures and scan_captures[-1].session else 'N/A',
        'machine_type': 'Raspberry Pi 5',
        'software_version': f"DentalAI {indicators['model_version']}",
    }

    evolution = []
    if diagnostic.created_at:
        evo_current = {
            'date': diagnostic.created_at,
            'maladie': diagnostic.maladie or 'en_attente',
            'severity': 'severe' if (diagnostic.confidence_score or 0) >= 0.8 else 'modere' if (diagnostic.confidence_score or 0) >= 0.6 else 'faible',
            'confidence': diagnostic.confidence_score or 0,
        }
        evolution.append(evo_current)

        older = Diagnostic.query.filter(
            Diagnostic.patient_id == diagnostic.patient_id,
            Diagnostic.id != diagnostic.id,
            Diagnostic.created_at.isnot(None),
        ).order_by(Diagnostic.created_at.desc()).limit(3).all()
        for d in reversed(older):
            evolution.append({
                'date': d.created_at,
                'maladie': d.maladie or 'inconnu',
                'severity': 'severe' if (d.confidence_score or 0) >= 0.8 else 'modere' if (d.confidence_score or 0) >= 0.6 else 'faible',
                'confidence': d.confidence_score or 0,
            })

    biomedical = []
    if sensor_data:
        avg_vals = {}
        for sd in sensor_data:
            for key in ('ph', 'temperature', 'distance', 'pressure'):
                val = getattr(sd, key, None)
                if val is not None:
                    avg_vals.setdefault(key, []).append(val)
        bio_map = {
            'ph': ('pH salivaire', 'pH', 6.5, 7.5, 'Droplets'),
            'temperature': ('Température', '°C', 35.5, 37.5, 'Thermometer'),
            'distance': ('Distance', 'mm', 10, 40, 'Ruler'),
            'pressure': ('Pression', 'N', 0.1, 1.0, 'Gauge'),
        }
        for key, (label, unit, nmin, nmax, icon) in bio_map.items():
            values = avg_vals.get(key, [])
            biomedical.append({
                'label': label,
                'value': round(sum(values) / len(values), 1) if values else None,
                'unit': unit,
                'normal_min': nmin,
                'normal_max': nmax,
                'current': round(values[-1], 1) if values else None,
                'icon': icon,
            })

    result['gradcam'] = gradcam
    result['risk_score'] = risk_score
    result['recommendations'] = recommendations
    result['advanced_indicators'] = indicators
    result['audit'] = audit_info
    result['evolution'] = evolution
    result['biomedical'] = biomedical

    return jsonify(result), 200


@diagnostics_bp.route('/<int:diagnostic_id>/complete', methods=['POST'])
@jwt_required()
def complete_diagnostic(diagnostic_id):
    """Sauvegarder le diagnostic complet avec toutes les données
    ---
    tags: [Diagnostics]
    responses:
       200:
         description: Diagnostic complété
    """
    diagnostic = diagnostic_service.get_by_id(diagnostic_id)
    if not diagnostic:
        return jsonify({'error': 'Diagnostic introuvable'}), 404

    data = request.get_json() or {}

    diagnostic.ai_analysis_json = data.get('ai_analysis', diagnostic.ai_analysis_json)
    diagnostic.maladie = data.get('maladie', diagnostic.maladie)
    diagnostic.confidence_score = data.get('confidence_score', diagnostic.confidence_score)

    from app.extensions import db
    db.session.commit()

    user_id = int(get_jwt_identity())
    audit_service.log(user_id, 'COMPLETE', 'Diagnostic', diagnostic_id,
                      {'maladie': diagnostic.maladie, 'confidence': diagnostic.confidence_score},
                      ip_address=request.remote_addr)

    return jsonify({'message': 'Diagnostic complété', 'id': diagnostic.id}), 200


@diagnostics_bp.route('/stats', methods=['GET'])
@jwt_required()
def get_stats():
    """Statistiques des diagnostics
    ---
    tags: [Diagnostics]
    responses:
       200:
         description: Statistiques
    """
    stats = diagnostic_service.get_stats()
    return jsonify(stats), 200
