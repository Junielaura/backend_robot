from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity
from app.middleware.auth import role_required
from app.services.notification_service import NotificationService
from app.blueprints.notifications.dto import PaginationSchema

notifications_bp = Blueprint('notifications', __name__)
pagination_schema = PaginationSchema()


@notifications_bp.route('', methods=['GET'])
@jwt_required()
def get_notifications():
    """Lister les notifications de l'utilisateur connecté
    ---
    tags: [Notifications]
    security:
      - Bearer: []
    parameters:
      - in: query
        name: page
        type: integer
        default: 1
      - in: query
        name: per_page
        type: integer
        default: 20
      - in: query
        name: unread_only
        type: boolean
        default: false
    responses:
      200:
        description: Liste paginée des notifications
    """
    params = pagination_schema.load(request.args)
    user_id = int(get_jwt_identity())
    result = NotificationService.get_user_notifications(
        user_id,
        page=params['page'],
        per_page=params['per_page'],
        unread_only=params['unread_only'],
    )
    return jsonify(result), 200


@notifications_bp.route('/unread-count', methods=['GET'])
@jwt_required()
def unread_count():
    """Nombre de notifications non lues
    ---
    tags: [Notifications]
    security:
      - Bearer: []
    responses:
      200:
        description: Nombre de notifications non lues
    """
    user_id = int(get_jwt_identity())
    count = NotificationService.get_unread_count(user_id)
    return jsonify({'unread_count': count}), 200


@notifications_bp.route('/<int:notification_id>/read', methods=['PATCH'])
@jwt_required()
def mark_read(notification_id):
    """Marquer une notification comme lue
    ---
    tags: [Notifications]
    security:
      - Bearer: []
    parameters:
      - in: path
        name: notification_id
        type: integer
        required: true
    responses:
      200:
        description: Notification marquée comme lue
      404:
        description: Notification introuvable
    """
    user_id = int(get_jwt_identity())
    success = NotificationService.mark_as_read(notification_id, user_id)
    if not success:
        return jsonify({'error': 'Notification introuvable'}), 404
    return jsonify({'message': 'Notification marquée comme lue'}), 200


@notifications_bp.route('/read-all', methods=['PATCH'])
@jwt_required()
def mark_all_read():
    """Marquer toutes les notifications comme lues
    ---
    tags: [Notifications]
    security:
      - Bearer: []
    responses:
      200:
        description: Toutes les notifications marquées comme lues
    """
    user_id = int(get_jwt_identity())
    count = NotificationService.mark_all_as_read(user_id)
    return jsonify({'message': f'{count} notifications marquées comme lues'}), 200


@notifications_bp.route('/<int:notification_id>', methods=['DELETE'])
@jwt_required()
def delete_notification(notification_id):
    """Supprimer une notification
    ---
    tags: [Notifications]
    security:
      - Bearer: []
    parameters:
      - in: path
        name: notification_id
        type: integer
        required: true
    responses:
      200:
        description: Notification supprimée
      404:
        description: Notification introuvable
    """
    user_id = int(get_jwt_identity())
    success = NotificationService.delete(notification_id, user_id)
    if not success:
        return jsonify({'error': 'Notification introuvable'}), 404
    return jsonify({'message': 'Notification supprimée'}), 200
