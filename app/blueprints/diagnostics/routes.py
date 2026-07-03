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
