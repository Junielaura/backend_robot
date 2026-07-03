import os
from flask import Flask
from flask_cors import CORS
from flask_limiter import Limiter
from flask_limiter.util import get_remote_address
from config import config_by_name
from app.extensions import db, migrate, jwt, ma

limiter = Limiter(key_func=get_remote_address)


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

    from app.middleware.error_handler import register_error_handlers
    register_error_handlers(app)

    from app.blueprints.auth.routes import auth_bp
    from app.blueprints.patients.routes import patients_bp
    from app.blueprints.diagnostics.routes import diagnostics_bp
    from app.blueprints.monitoring.routes import monitoring_bp
    from app.blueprints.reports.routes import reports_bp
    from app.blueprints.images.routes import images_bp
    from app.blueprints.users.routes import users_bp
    from app.blueprints.audit.routes import audit_bp
    from app.blueprints.dashboard.routes import dashboard_bp

    app.register_blueprint(auth_bp, url_prefix='/api/auth')
    app.register_blueprint(patients_bp, url_prefix='/api/patients')
    app.register_blueprint(diagnostics_bp, url_prefix='/api/diagnostics')
    app.register_blueprint(monitoring_bp, url_prefix='/api/monitoring')
    app.register_blueprint(reports_bp, url_prefix='/api/reports')
    app.register_blueprint(images_bp, url_prefix='/api/images')
    app.register_blueprint(users_bp, url_prefix='/api/users')
    app.register_blueprint(audit_bp, url_prefix='/api/audit')
    app.register_blueprint(dashboard_bp, url_prefix='/api/dashboard')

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
    def health_check():
        return {'status': 'ok', 'message': 'Dental AI Diagnostic API is running'}

    return app
