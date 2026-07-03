from flask import jsonify
from flask_jwt_extended.exceptions import NoAuthorizationError
from jwt.exceptions import ExpiredSignatureError, InvalidTokenError


class APIError(Exception):
    def __init__(self, message: str, status_code: int = 400, payload: dict = None):
        super().__init__()
        self.message = message
        self.status_code = status_code
        self.payload = payload or {}

    def to_dict(self):
        rv = {'error': self.message, 'status_code': self.status_code}
        rv.update(self.payload)
        return rv


def register_error_handlers(app):
    @app.errorhandler(400)
    def bad_request(error):
        return jsonify({'error': 'Requête invalide', 'status_code': 400}), 400

    @app.errorhandler(401)
    def unauthorized(error):
        return jsonify({'error': 'Non autorisé', 'status_code': 401}), 401

    @app.errorhandler(403)
    def forbidden(error):
        return jsonify({'error': 'Accès interdit', 'status_code': 403}), 403

    @app.errorhandler(404)
    def not_found(error):
        return jsonify({'error': 'Ressource introuvable', 'status_code': 404}), 404

    @app.errorhandler(422)
    def unprocessable(error):
        return jsonify({'error': 'Données invalides', 'status_code': 422}), 422

    @app.errorhandler(429)
    def too_many_requests(error):
        return jsonify({'error': 'Trop de requêtes. Veuillez réessayer plus tard.', 'status_code': 429}), 429

    @app.errorhandler(500)
    def internal_error(error):
        return jsonify({'error': 'Erreur interne du serveur', 'status_code': 500}), 500

    @app.errorhandler(NoAuthorizationError)
    def handle_no_auth(error):
        return jsonify({'error': 'Token manquant ou invalide', 'status_code': 401}), 401

    @app.errorhandler(ExpiredSignatureError)
    def handle_expired_token(error):
        return jsonify({'error': 'Token expiré', 'status_code': 401}), 401

    @app.errorhandler(InvalidTokenError)
    def handle_invalid_token(error):
        return jsonify({'error': 'Token invalide', 'status_code': 401}), 401
