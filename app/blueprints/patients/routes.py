from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity
from app.services import patient_service, audit_service
from app.blueprints.patients.dto import PatientSchema, MedicalRecordSchema

patients_bp = Blueprint('patients', __name__)
patient_schema = PatientSchema()
medical_record_schema = MedicalRecordSchema()


@patients_bp.route('', methods=['GET'])
@jwt_required()
def list_patients():
    """Liste des patients avec pagination et recherche
    ---
    tags: [Patients]
    parameters:
      - name: page
        in: query
        type: integer
      - name: per_page
        in: query
        type: integer
      - name: search
        in: query
        type: string
      - name: sort_by
        in: query
        type: string
      - name: sort_order
        in: query
        type: string
    responses:
      200:
        description: Liste paginée des patients
    """
    page = request.args.get('page', 1, type=int)
    per_page = min(request.args.get('per_page', 20, type=int), 100)
    search = request.args.get('search', None)
    sort_by = request.args.get('sort_by', 'created_at')
    sort_order = request.args.get('sort_order', 'desc')

    result = patient_service.list(page, per_page, search, sort_by, sort_order)
    return jsonify(result), 200


@patients_bp.route('', methods=['POST'])
@jwt_required()
def create_patient():
    """Créer un nouveau patient
    ---
    tags: [Patients]
    responses:
      201:
        description: Patient créé
    """
    data = request.get_json()
    try:
        data = patient_schema.load(data)
    except Exception as e:
        return jsonify({'error': 'Données invalides', 'details': str(e)}), 422

    user_id = int(get_jwt_identity())
    patient, error = patient_service.create(data, user_id)
    if error:
        return jsonify({'error': error}), 400

    audit_service.log(user_id, 'CREATE', 'Patient', patient.id,
                      ip_address=request.remote_addr)
    return jsonify(patient.to_dict()), 201


@patients_bp.route('/<int:patient_id>', methods=['GET'])
@jwt_required()
def get_patient(patient_id):
    """Détail d'un patient
    ---
    tags: [Patients]
    responses:
      200:
        description: Informations du patient
    """
    patient = patient_service.get_by_id(patient_id)
    if not patient:
        return jsonify({'error': 'Patient introuvable'}), 404
    return jsonify(patient.to_dict()), 200


@patients_bp.route('/<int:patient_id>', methods=['PUT'])
@jwt_required()
def update_patient(patient_id):
    """Modifier un patient
    ---
    tags: [Patients]
    responses:
      200:
        description: Patient modifié
    """
    data = request.get_json()
    try:
        data = patient_schema.load(data, partial=True)
    except Exception as e:
        return jsonify({'error': 'Données invalides', 'details': str(e)}), 422

    user_id = int(get_jwt_identity())
    patient, error = patient_service.update(patient_id, data)
    if error:
        return jsonify({'error': error}), 400

    audit_service.log(user_id, 'UPDATE', 'Patient', patient_id,
                      ip_address=request.remote_addr)
    return jsonify(patient.to_dict()), 200


@patients_bp.route('/<int:patient_id>', methods=['DELETE'])
@jwt_required()
def delete_patient(patient_id):
    """Supprimer un patient
    ---
    tags: [Patients]
    responses:
      200:
        description: Patient supprimé
    """
    user_id = int(get_jwt_identity())
    success, error = patient_service.delete(patient_id)
    if not success:
        return jsonify({'error': error}), 400

    audit_service.log(user_id, 'DELETE', 'Patient', patient_id,
                      ip_address=request.remote_addr)
    return jsonify({'message': 'Patient supprimé avec succès'}), 200


@patients_bp.route('/<int:patient_id>/medical-record', methods=['GET'])
@jwt_required()
def get_medical_record(patient_id):
    """Dossier médical du patient
    ---
    tags: [Patients]
    responses:
      200:
        description: Dossier médical
    """
    record = patient_service.get_medical_record(patient_id)
    if not record:
        return jsonify({'error': 'Dossier médical introuvable'}), 404
    return jsonify(record.to_dict()), 200


@patients_bp.route('/<int:patient_id>/medical-record', methods=['PUT'])
@jwt_required()
def update_medical_record(patient_id):
    """Modifier le dossier médical
    ---
    tags: [Patients]
    responses:
      200:
        description: Dossier médical modifié
    """
    data = request.get_json()
    user_id = int(get_jwt_identity())
    record, error = patient_service.update_medical_record(patient_id, data)
    if error:
        return jsonify({'error': error}), 400

    audit_service.log(user_id, 'UPDATE', 'MedicalRecord', patient_id,
                      ip_address=request.remote_addr)
    return jsonify(record.to_dict()), 200
