from flask import Blueprint, request, jsonify, send_file, current_app
from flask_jwt_extended import jwt_required, get_jwt_identity
from app.services import report_service, audit_service

reports_bp = Blueprint('reports', __name__)


@reports_bp.route('', methods=['GET'])
@jwt_required()
def list_reports():
    """Liste des rapports
    ---
    tags: [Rapports]
    responses:
      200:
        description: Liste paginée des rapports
    """
    page = request.args.get('page', 1, type=int)
    per_page = min(request.args.get('per_page', 20, type=int), 100)
    user_id = int(get_jwt_identity())
    result = report_service.list(page, per_page)
    return jsonify(result), 200


@reports_bp.route('/<int:report_id>', methods=['GET'])
@jwt_required()
def get_report(report_id):
    """Détail d'un rapport
    ---
    tags: [Rapports]
    responses:
      200:
        description: Informations du rapport
    """
    report = report_service.get_by_id(report_id)
    if not report:
        return jsonify({'error': 'Rapport introuvable'}), 404
    return jsonify(report.to_dict()), 200


@reports_bp.route('/generate', methods=['POST'])
@jwt_required()
def generate_report():
    """Générer un rapport PDF
    ---
    tags: [Rapports]
    responses:
      201:
        description: Rapport généré
    """
    data = request.get_json()
    diagnostic_id = data.get('diagnostic_id')
    if not diagnostic_id:
        return jsonify({'error': 'diagnostic_id requis'}), 422

    user_id = int(get_jwt_identity())
    upload_folder = current_app.config['UPLOAD_FOLDER']
    report, error = report_service.generate_pdf(diagnostic_id, user_id, upload_folder)
    if error:
        return jsonify({'error': error}), 400

    audit_service.log(user_id, 'GENERATE', 'Report', report.id,
                      {'diagnostic_id': diagnostic_id},
                      ip_address=request.remote_addr)
    return jsonify(report.to_dict()), 201


@reports_bp.route('/<int:report_id>/download', methods=['GET'])
@jwt_required()
def download_report(report_id):
    """Télécharger un rapport PDF
    ---
    tags: [Rapports]
    responses:
      200:
        description: Fichier PDF
    """
    report = report_service.get_by_id(report_id)
    if not report:
        return jsonify({'error': 'Rapport introuvable'}), 404

    audit_service.log(int(get_jwt_identity()), 'DOWNLOAD', 'Report', report_id)
    return send_file(report.file_path, as_attachment=True,
                     download_name=f"rapport_{report_id}.pdf",
                     mimetype='application/pdf')
