from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity
from app.services import sensor_service
from app.blueprints.monitoring.dto import SensorDataSchema
import uuid

monitoring_bp = Blueprint('monitoring', __name__)
sensor_data_schema = SensorDataSchema()

_active_sessions = {}


@monitoring_bp.route('/current', methods=['GET'])
@jwt_required()
def get_current():
    """Dernières mesures des capteurs
    ---
    tags: [Monitoring]
    parameters:
      - name: session_id
        in: query
        type: string
    responses:
      200:
        description: Dernières mesures
    """
    session_id = request.args.get('session_id')
    if not session_id:
        latest = sensor_service.get_latest_sessions(1)
        if latest:
            session_id = latest[0].session_id
        else:
            return jsonify({'data': None, 'message': 'Aucune donnée disponible'}), 200

    data = sensor_service.get_current(session_id)
    return jsonify({'data': data.to_dict() if data else None}), 200


@monitoring_bp.route('/history', methods=['GET'])
@jwt_required()
def get_history():
    """Historique des mesures capteurs
    ---
    tags: [Monitoring]
    parameters:
      - name: session_id
        in: query
        type: string
        required: true
      - name: minutes
        in: query
        type: integer
    responses:
      200:
        description: Historique des mesures
    """
    session_id = request.args.get('session_id')
    minutes = request.args.get('minutes', 60, type=int)

    if not session_id:
        return jsonify({'error': 'session_id requis'}), 400

    data = sensor_service.get_history(session_id, minutes)
    return jsonify({
        'data': [d.to_dict() for d in data],
        'count': len(data),
    }), 200


@monitoring_bp.route('/record', methods=['POST'])
@jwt_required()
def record_data():
    """Enregistrer une mesure capteur
    ---
    tags: [Monitoring]
    responses:
      201:
        description: Mesure enregistrée
    """
    data = request.get_json()
    errors = sensor_data_schema.validate(data)
    if errors:
        return jsonify({'error': 'Données invalides', 'details': errors}), 422

    record = sensor_service.record(data['session_id'], data)
    return jsonify(record.to_dict()), 201


@monitoring_bp.route('/session/start', methods=['POST'])
@jwt_required()
def start_session():
    """Démarrer une session de monitoring
    ---
    tags: [Monitoring]
    responses:
      200:
        description: Session démarrée
    """
    session_id = str(uuid.uuid4())
    _active_sessions[session_id] = True
    return jsonify({
        'session_id': session_id,
        'message': 'Session de monitoring démarrée',
    }), 200


@monitoring_bp.route('/session/stop', methods=['POST'])
@jwt_required()
def stop_session():
    """Arrêter une session de monitoring
    ---
    tags: [Monitoring]
    responses:
      200:
        description: Session arrêtée
    """
    data = request.get_json()
    session_id = data.get('session_id')
    if session_id and session_id in _active_sessions:
        del _active_sessions[session_id]
    return jsonify({'message': 'Session arrêtée'}), 200


@monitoring_bp.route('/stats', methods=['GET'])
@jwt_required()
def get_stats():
    """Statistiques des mesures
    ---
    tags: [Monitoring]
    responses:
      200:
        description: Statistiques
    """
    session_id = request.args.get('session_id')
    if not session_id:
        return jsonify({'error': 'session_id requis'}), 400
    stats = sensor_service.get_stats(session_id)
    return jsonify(stats), 200
