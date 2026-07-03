from functools import wraps
from flask import jsonify
from flask_jwt_extended import verify_jwt_in_request, get_jwt


def jwt_required(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        try:
            verify_jwt_in_request()
        except Exception:
            return jsonify({'error': 'Authentification requise', 'status_code': 401}), 401
        return fn(*args, **kwargs)
    return wrapper


def role_required(*roles: str):
    def decorator(fn):
        @wraps(fn)
        def wrapper(*args, **kwargs):
            try:
                verify_jwt_in_request()
                claims = get_jwt()
                if claims.get('role') not in roles:
                    return jsonify({
                        'error': 'Accès interdit. Rôle insuffisant.',
                        'status_code': 403,
                        'required_roles': list(roles),
                    }), 403
            except Exception:
                return jsonify({'error': 'Authentification requise', 'status_code': 401}), 401
            return fn(*args, **kwargs)
        return wrapper
    return decorator
