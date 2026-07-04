import logging
from flask import jsonify
from flask_jwt_extended.exceptions import NoAuthorizationError
from jwt.exceptions import ExpiredSignatureError, InvalidTokenError

logger = logging.getLogger(__name__)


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


ERROR_MAP = {
    400: 'Requête invalide',
    401: 'Non autorisé',
    403: 'Accès interdit',
    404: 'Ressource introuvable',
    422: 'Données invalides',
    429: 'Trop de requêtes. Veuillez réessayer plus tard.',
    500: 'Erreur interne du serveur',
}


def register_error_handlers(app):
    @app.errorhandler(APIError)
    def handle_api_error(error):
        logger.warning('APIError %d: %s', error.status_code, error.message)
        return jsonify(error.to_dict()), error.status_code

    @app.errorhandler(400)
    def bad_request(error):
        logger.warning('400: %s', error)
        return jsonify({'error': ERROR_MAP[400], 'status_code': 400}), 400

    @app.errorhandler(401)
    def unauthorized(error):
        logger.warning('401: %s', error)
        return jsonify({'error': ERROR_MAP[401], 'status_code': 401}), 401

    @app.errorhandler(403)
    def forbidden(error):
        logger.warning('403: %s', error)
        return jsonify({'error': ERROR_MAP[403], 'status_code': 403}), 403

    @app.errorhandler(404)
    def not_found(error):
        logger.warning('404: %s', error)
        return jsonify({'error': ERROR_MAP[404], 'status_code': 404}), 404

    @app.errorhandler(422)
    def unprocessable(error):
        logger.warning('422: %s', error)
        return jsonify({'error': ERROR_MAP[422], 'status_code': 422}), 422

    @app.errorhandler(429)
    def too_many_requests(error):
        logger.warning('429: %s', error)
        return jsonify({'error': ERROR_MAP[429], 'status_code': 429}), 429

    @app.errorhandler(500)
    def internal_error(error):
        logger.exception('Erreur interne 500: %s', error)
        return jsonify({'error': ERROR_MAP[500], 'status_code': 500}), 500

    @app.errorhandler(NoAuthorizationError)
    def handle_no_auth(error):
        logger.warning('JWT NoAuthorizationError: %s', error)
        return jsonify({'error': 'Token manquant ou invalide', 'status_code': 401}), 401

    @app.errorhandler(ExpiredSignatureError)
    def handle_expired_token(error):
        logger.warning('JWT ExpiredSignatureError: %s', error)
        return jsonify({'error': 'Token expiré', 'status_code': 401}), 401

    @app.errorhandler(InvalidTokenError)
    def handle_invalid_token(error):
        logger.warning('JWT InvalidTokenError: %s', error)
        return jsonify({'error': 'Token invalide', 'status_code': 401}), 401

    @app.errorhandler(Exception)
    def handle_unhandled(error):
        logger.exception('Erreur non gérée: %s', error)
        return jsonify({'error': ERROR_MAP[500], 'status_code': 500}), 500
