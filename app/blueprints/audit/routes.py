from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required
from app.middleware.auth import role_required
from app.repositories import AuditRepository

audit_bp = Blueprint('audit', __name__)
audit_repo = AuditRepository()


@audit_bp.route('', methods=['GET'])
@jwt_required()
@role_required('admin')
def list_audit_logs():
    """Liste des logs d'audit (Admin uniquement)
    ---
    tags: [Audit]
    responses:
      200:
        description: Logs d'audit paginés
    """
    page = request.args.get('page', 1, type=int)
    per_page = min(request.args.get('per_page', 20, type=int), 100)
    action = request.args.get('action', None)
    entity_type = request.args.get('entity_type', None)
    user_id = request.args.get('user_id', None, type=int)

    filters = {}
    if action:
        filters['action'] = action
    if entity_type:
        filters['entity_type'] = entity_type
    if user_id:
        filters['user_id'] = user_id

    logs, total = audit_repo.get_all(page, per_page, 'created_at', 'desc', **filters)
    return jsonify({
        'items': [log.to_dict() for log in logs],
        'total': total,
        'page': page,
        'per_page': per_page,
        'pages': (total + per_page - 1) // per_page if total > 0 else 0,
    }), 200
