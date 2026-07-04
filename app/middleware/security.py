from flask import g, request
import time
import logging

logger = logging.getLogger(__name__)


class SecurityMiddleware:
    def __init__(self, app):
        self.app = app
        self._register()

    def _register(self):
        @self.app.before_request
        def before_request():
            g.start_time = time.time()

        @self.app.after_request
        def after_request(response):
            headers = self.app.config.get('SECURITY_HEADERS', {})
            for key, value in headers.items():
                if key == 'X-Frame-Options' and request.path.startswith('/apidocs/'):
                    continue
                response.headers.setdefault(key, value)

            response.headers.setdefault('Server', 'DentalAI')

            if hasattr(g, 'start_time'):
                elapsed = time.time() - g.start_time
                response.headers.setdefault('X-Response-Time', f'{elapsed:.3f}s')

            return response

        @self.app.errorhandler(500)
        def _handle_500(error):
            logger.exception('Erreur interne')
            return {'error': 'Erreur interne du serveur', 'status_code': 500}, 500
