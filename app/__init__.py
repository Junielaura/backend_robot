import os
import logging
from flask import Flask
from flask_cors import CORS
from flask_limiter import Limiter
from flask_limiter.util import get_remote_address
from config import config_by_name
from app.extensions import db, migrate, jwt, ma

limiter = Limiter(
    key_func=get_remote_address,
    storage_uri=os.environ.get('REDIS_URL', 'redis://localhost:6379/0'),
    storage_options={'socket_connect_timeout': 5},
    strategy='fixed-window',
)

logger = logging.getLogger(__name__)


def create_app(config_name=None):
    if config_name is None:
        config_name = os.environ.get('FLASK_ENV', 'development')

    app = Flask(__name__, template_folder='templates', static_folder='static')
    app.config.from_object(config_by_name[config_name])

    db.init_app(app)
    migrate.init_app(app, db)
    jwt.init_app(app)
    ma.init_app(app)
    CORS(app, origins=app.config['CORS_ORIGINS'], supports_credentials=True)
    limiter.init_app(app)

    os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)

    from app.logging_config import setup_logging
    setup_logging(app)

    from app.middleware.error_handler import register_error_handlers
    register_error_handlers(app)

    from app.middleware.security import SecurityMiddleware
    SecurityMiddleware(app)

    from app.blueprints.auth.routes import auth_bp
    from app.blueprints.patients.routes import patients_bp
    from app.blueprints.diagnostics.routes import diagnostics_bp
    from app.blueprints.monitoring.routes import monitoring_bp
    from app.blueprints.reports.routes import reports_bp
    from app.blueprints.images.routes import images_bp
    from app.blueprints.users.routes import users_bp
    from app.blueprints.audit.routes import audit_bp
    from app.blueprints.dashboard.routes import dashboard_bp
    from app.blueprints.notifications.routes import notifications_bp
    from app.blueprints.hardware.routes import hardware_bp
    from app.blueprints.scan.routes import scan_bp
    from app.blueprints.quality.routes import quality_bp
    from app.routes.system import system_bp

    app.register_blueprint(auth_bp, url_prefix='/api/auth')
    app.register_blueprint(patients_bp, url_prefix='/api/patients')
    app.register_blueprint(diagnostics_bp, url_prefix='/api/diagnostics')
    app.register_blueprint(monitoring_bp, url_prefix='/api/monitoring')
    app.register_blueprint(reports_bp, url_prefix='/api/reports')
    app.register_blueprint(images_bp, url_prefix='/api/images')
    app.register_blueprint(users_bp, url_prefix='/api/users')
    app.register_blueprint(audit_bp, url_prefix='/api/audit')
    app.register_blueprint(dashboard_bp, url_prefix='/api/dashboard')
    app.register_blueprint(notifications_bp, url_prefix='/api/notifications')
    app.register_blueprint(hardware_bp, url_prefix='/api/hardware')
    app.register_blueprint(scan_bp, url_prefix='/api/scan')
    app.register_blueprint(quality_bp, url_prefix='/api/quality')
    app.register_blueprint(system_bp)

    _configure_rate_limits(app)
    _init_celery(app)
    _init_websocket(app)

    from flasgger import Swagger
    Swagger(app, template={
        'info': {
            'title': 'Dental AI Diagnostic API',
            'description': 'API REST pour le système intelligent de diagnostic des maladies dentaires',
            'version': '1.0.0',
        },
        'securityDefinitions': {
            'Bearer': {
                'type': 'apiKey',
                'name': 'Authorization',
                'in': 'header',
                'description': 'JWT Authorization header using the Bearer scheme. Example: "Bearer {token}"',
            }
        },
        'security': [{'Bearer': []}],
    })

    @app.route('/api/health')
    @limiter.exempt
    def health_check():
        return {'status': 'ok', 'message': 'Dental AI Diagnostic API is running'}

    logger.info('Application created | env=%s', config_name)
    return app


def _configure_rate_limits(app):
    limits = app.config.get('RATE_LIMITS', {})
    for route, limit_str in limits.items():
        if route == 'auth/login':
            for rule in app.url_map.iter_rules():
                if rule.endpoint == 'auth.login':
                    limiter.limit(limit_str, per_method=True)(app.view_functions['auth.login'])
                    logger.info('Rate limit applied: %s -> %s', route, limit_str)
        elif route == 'auth/refresh':
            for rule in app.url_map.iter_rules():
                if rule.endpoint == 'auth.refresh':
                    limiter.limit(limit_str, per_method=True)(app.view_functions['auth.refresh'])
        elif route == 'auth/forgot-password':
            for rule in app.url_map.iter_rules():
                if rule.endpoint == 'auth.forgot_password':
                    limiter.limit(limit_str)(app.view_functions['auth.forgot_password'])
        elif route == 'auth/reset-password':
            for rule in app.url_map.iter_rules():
                if rule.endpoint == 'auth.reset_password':
                    limiter.limit(limit_str)(app.view_functions['auth.reset_password'])
        elif route == 'monitoring/record':
            for rule in app.url_map.iter_rules():
                if rule.endpoint == 'monitoring.record_session':
                    limiter.limit(limit_str)(app.view_functions['monitoring.record_session'])
        elif route == 'images/upload':
            for rule in app.url_map.iter_rules():
                if rule.endpoint == 'images.upload_image':
                    limiter.limit(limit_str)(app.view_functions['images.upload_image'])
        elif route == 'scan/start-session':
            for rule in app.url_map.iter_rules():
                if rule.endpoint == 'scan.start_session':
                    limiter.limit(limit_str)(app.view_functions['scan.start_session'])
        elif route == 'scan/capture':
            for rule in app.url_map.iter_rules():
                if rule.endpoint == 'scan.capture_image':
                    limiter.limit(limit_str)(app.view_functions['scan.capture_image'])
        elif route == 'scan/analyze':
            for rule in app.url_map.iter_rules():
                if rule.endpoint == 'scan.analyze_image':
                    limiter.limit(limit_str)(app.view_functions['scan.analyze_image'])


def _init_celery(app):
    try:
        from app.celery_app import init_celery
        init_celery(app)
        logger.info('Celery initialized | broker=%s', app.config['CELERY_BROKER_URL'])
    except Exception as exc:
        logger.warning('Celery initialization failed: %s', exc)


def _init_websocket(app):
    try:
        from app.websocket import init_socketio
        init_socketio(app)
        logger.info('WebSocket initialized')
    except Exception as exc:
        logger.warning('WebSocket initialization failed: %s', exc)
