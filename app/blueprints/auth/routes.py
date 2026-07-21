from flask import Blueprint, request, jsonify
from flask_jwt_extended import get_jwt_identity, jwt_required
from app.extensions import db
from app.services import auth_service, audit_service
from app.middleware.auth import role_required
from app.blueprints.auth.dto import (
    LoginSchema, ForgotPasswordSchema, ResetPasswordSchema,
    CreateUserSchema, UpdateUserSchema, RegisterSchema,
)
from app.middleware.error_handler import APIError

auth_bp = Blueprint('auth', __name__)
login_schema = LoginSchema()
forgot_schema = ForgotPasswordSchema()
reset_schema = ResetPasswordSchema()
create_user_schema = CreateUserSchema()
update_user_schema = UpdateUserSchema()
register_schema = RegisterSchema()


@auth_bp.route('/login', methods=['POST'])
def login():
    """Authentification utilisateur
    ---
    tags: [Auth]
    parameters:
      - in: body
        name: body
        required: true
        schema:
          type: object
          properties:
            email:
              type: string
              example: dentiste@example.com
            password:
              type: string
              example: Password@123
    responses:
      200:
        description: Login réussi
      401:
        description: Identifiants invalides
    """
    data = request.get_json()
    errors = login_schema.validate(data)
    if errors:
        return jsonify({'error': 'Données invalides', 'details': errors}), 422

    result, error = auth_service.login(
        data['email'], data['password'],
        ip_address=request.remote_addr,
        user_agent=request.headers.get('User-Agent'),
    )
    if error:
        return jsonify({'error': error}), 401

    return jsonify(result), 200


@auth_bp.route('/register', methods=['POST'])
def register():
    """Inscription d'un nouveau dentiste
    ---
    tags: [Auth]
    parameters:
      - in: body
        name: body
        required: true
        schema:
          type: object
          properties:
            email:
              type: string
            password:
              type: string
            full_name:
              type: string
            phone:
              type: string
    responses:
      201:
        description: Compte créé avec succès
      422:
        description: Données invalides
    """
    data = request.get_json()
    errors = register_schema.validate(data)
    if errors:
        return jsonify({'error': 'Données invalides', 'details': errors}), 422

    data['role'] = 'dentiste'
    user, error = auth_service.create_user(data)
    if error:
        return jsonify({'error': error}), 409

    tokens = auth_service.refresh_token(user)
    audit_service.log(user.id, 'REGISTER', 'User', user.id,
                      ip_address=request.remote_addr,
                      user_agent=request.headers.get('User-Agent'))

    return jsonify({
        'user': user.to_dict(),
        'access_token': tokens['access_token'],
        'refresh_token': tokens['refresh_token'],
    }), 201


@auth_bp.route('/refresh', methods=['POST'])
@jwt_required(refresh=True)
def refresh():
    """Rafraîchir le token JWT
    ---
    tags: [Auth]
    responses:
      200:
        description: Token rafraîchi
    """
    from flask_jwt_extended import get_jwt_identity
    user_id = int(get_jwt_identity())
    user = auth_service.get_profile(user_id)
    if not user:
        return jsonify({'error': 'Utilisateur introuvable'}), 404

    tokens = auth_service.refresh_token(user)
    return jsonify(tokens), 200


@auth_bp.route('/logout', methods=['POST'])
@jwt_required()
def logout():
    """Déconnexion
    ---
    tags: [Auth]
    responses:
      200:
        description: Déconnexion réussie
    """
    user_id = int(get_jwt_identity())
    audit_service.log(user_id, 'LOGOUT', 'User', user_id,
                      ip_address=request.remote_addr,
                      user_agent=request.headers.get('User-Agent'))
    return jsonify({'message': 'Déconnexion réussie'}), 200


@auth_bp.route('/me', methods=['GET'])
@jwt_required()
def get_profile():
    """Profil de l'utilisateur connecté
    ---
    tags: [Auth]
    responses:
       200:
         description: Informations du profil
    """
    user_id = int(get_jwt_identity())
    user = auth_service.get_profile(user_id)
    if not user:
        return jsonify({'error': 'Utilisateur introuvable'}), 404
    return jsonify(user.to_dict()), 200


@auth_bp.route('/me', methods=['PUT'])
@jwt_required()
def update_profile():
    """Mettre à jour le profil de l'utilisateur connecté
    ---
    tags: [Auth]
    responses:
       200:
         description: Profil mis à jour
    """
    user_id = int(get_jwt_identity())
    data = request.get_json() or {}
    user = auth_service.get_profile(user_id)
    if not user:
        return jsonify({'error': 'Utilisateur introuvable'}), 404

    if 'full_name' in data:
        user.full_name = data['full_name']
    if 'email' in data:
        user.email = data['email']
    if 'phone' in data:
        user.phone = data['phone']
    if 'password' in data and data['password']:
        user.set_password(data['password'])

    db.session.commit()
    return jsonify(user.to_dict()), 200


@auth_bp.route('/forgot-password', methods=['POST'])
def forgot_password():
    """Demande de réinitialisation de mot de passe
    ---
    tags: [Auth]
    parameters:
      - in: body
        name: body
        required: true
        schema:
          type: object
          properties:
            email:
              type: string
    responses:
      200:
        description: Email envoyé si le compte existe
    """
    data = request.get_json()
    errors = forgot_schema.validate(data)
    if errors:
        return jsonify({'error': 'Données invalides', 'details': errors}), 422

    success, message = auth_service.forgot_password(data['email'])
    return jsonify({'message': message, 'token': message if 'eyJ' in message else None}), 200


@auth_bp.route('/reset-password', methods=['POST'])
def reset_password():
    """Réinitialisation du mot de passe
    ---
    tags: [Auth]
    parameters:
      - in: body
        name: body
        required: true
        schema:
          type: object
          properties:
            token:
              type: string
            password:
              type: string
    responses:
      200:
        description: Mot de passe réinitialisé
    """
    from flask_jwt_extended import decode_token
    data = request.get_json()
    errors = reset_schema.validate(data)
    if errors:
        return jsonify({'error': 'Données invalides', 'details': errors}), 422

    try:
        decoded = decode_token(data['token'])
        user_id = int(decoded['sub'])
        success, message = auth_service.reset_password(user_id, data['password'])
        if not success:
            return jsonify({'error': message}), 400
        return jsonify({'message': message}), 200
    except Exception:
        return jsonify({'error': 'Token invalide ou expiré'}), 401
