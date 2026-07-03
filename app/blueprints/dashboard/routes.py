from flask import Blueprint, jsonify
from flask_jwt_extended import jwt_required
from app.services.patient_service import PatientService
from app.services.diagnostic_service import DiagnosticService

dashboard_bp = Blueprint('dashboard', __name__)
patient_service = PatientService()
diagnostic_service = DiagnosticService()


@dashboard_bp.route('/stats', methods=['GET'])
@jwt_required()
def get_dashboard_stats():
    """Statistiques consolidées du tableau de bord
    ---
    tags: [Dashboard]
    responses:
      200:
        description: Statistiques dashboard
    """
    total_patients = patient_service.repo.count()
    diag_stats = diagnostic_service.get_stats()
    recent_diagnostics = diagnostic_service.get_recent(limit=5)

    return jsonify({
        'total_patients': total_patients,
        'total_diagnostics': diag_stats.get('total', 0),
        'en_attente': diag_stats.get('en_attente', 0),
        'confirme': diag_stats.get('confirme', 0),
        'recent_diagnostics': [d.to_dict() for d in recent_diagnostics],
    }), 200
