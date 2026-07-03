from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity
from app.services import auth_service, audit_service
from app.middleware.auth import role_required
from app.repositories import UserRepository
from app.blueprints.users.dto import CreateUserSchema, UpdateUserSchema

users_bp = Blueprint('users', __name__)
create_schema = CreateUserSchema()
update_schema = UpdateUserSchema()
user_repo = UserRepository()


@users_bp.route('', methods=['GET'])
@jwt_required()
@role_required('admin')
def list_users():
    """Liste des utilisateurs (Admin uniquement)
    ---
    tags: [Utilisateurs]
    responses:
      200:
        description: Liste des utilisateurs
    """
    page = request.args.get('page', 1, type=int)
    per_page = min(request.args.get('per_page', 20, type=int), 100)
    role = request.args.get('role', None)
    filters = {}
    if role:
        filters['role'] = role
    users, total = user_repo.get_all(page, per_page, 'created_at', 'desc', **filters)
    return jsonify({
        'items': [u.to_dict() for u in users],
        'total': total,
        'page': page,
        'per_page': per_page,
        'pages': (total + per_page - 1) // per_page if total > 0 else 0,
    }), 200


@users_bp.route('', methods=['POST'])
@jwt_required()
@role_required('admin')
def create_user():
    """Créer un utilisateur (Admin uniquement)
    ---
    tags: [Utilisateurs]
    responses:
      201:
        description: Utilisateur créé
    """
    data = request.get_json()
    errors = create_schema.validate(data)
    if errors:
        return jsonify({'error': 'Données invalides', 'details': errors}), 422

    user, error = auth_service.create_user(data)
    if error:
        return jsonify({'error': error}), 400

    user_id = int(get_jwt_identity())
    audit_service.log(user_id, 'CREATE', 'User', user.id,
                      ip_address=request.remote_addr)
    return jsonify(user.to_dict()), 201


@users_bp.route('/<int:user_id>', methods=['GET'])
@jwt_required()
@role_required('admin')
def get_user(user_id):
    """Détail d'un utilisateur
    ---
    tags: [Utilisateurs]
    responses:
      200:
        description: Informations de l'utilisateur
    """
    user = user_repo.get_by_id(user_id)
    if not user:
        return jsonify({'error': 'Utilisateur introuvable'}), 404
    return jsonify(user.to_dict()), 200


@users_bp.route('/<int:user_id>', methods=['PUT'])
@jwt_required()
@role_required('admin')
def update_user(user_id):
    """Modifier un utilisateur (Admin uniquement)
    ---
    tags: [Utilisateurs]
    responses:
      200:
        description: Utilisateur modifié
    """
    data = request.get_json()
    errors = update_schema.validate(data)
    if errors:
        return jsonify({'error': 'Données invalides', 'details': errors}), 422

    user = user_repo.get_by_id(user_id)
    if not user:
        return jsonify({'error': 'Utilisateur introuvable'}), 404

    if 'password' in data and data['password']:
        user.set_password(data['password'])

    update_data = {k: v for k, v in data.items() if k != 'password' and v is not None}
    if update_data:
        user = user_repo.update(user, **update_data)

    admin_id = int(get_jwt_identity())
    audit_service.log(admin_id, 'UPDATE', 'User', user_id,
                      ip_address=request.remote_addr)
    return jsonify(user.to_dict()), 200


@users_bp.route('/<int:user_id>', methods=['DELETE'])
@jwt_required()
@role_required('admin')
def delete_user(user_id):
    """Supprimer un utilisateur (Admin uniquement)
    ---
    tags: [Utilisateurs]
    responses:
      200:
        description: Utilisateur supprimé
    """
    user = user_repo.get_by_id(user_id)
    if not user:
        return jsonify({'error': 'Utilisateur introuvable'}), 404

    if user.id == int(get_jwt_identity()):
        return jsonify({'error': 'Vous ne pouvez pas vous supprimer vous-même'}), 400

    user_repo.delete(user)
    audit_service.log(int(get_jwt_identity()), 'DELETE', 'User', user_id,
                      ip_address=request.remote_addr)
    return jsonify({'message': 'Utilisateur supprimé'}), 200
