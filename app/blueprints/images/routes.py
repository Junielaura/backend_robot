import os
from functools import wraps
from flask import Blueprint, request, jsonify, send_file, current_app
from flask_jwt_extended import jwt_required, verify_jwt_in_request
from app.services import image_service

images_bp = Blueprint('images', __name__)


def jwt_optional(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        try:
            verify_jwt_in_request()
        except Exception:
            pass
        return fn(*args, **kwargs)
    return wrapper


@images_bp.route('/upload', methods=['POST'])
@jwt_required()
def upload_image():
    if 'file' not in request.files:
        return jsonify({'error': 'Aucun fichier fourni'}), 400

    file = request.files['file']
    diagnostic_id = request.form.get('diagnostic_id', type=int)

    if not diagnostic_id:
        return jsonify({'error': 'diagnostic_id requis'}), 422

    if not file or not image_service.allowed_file(file.filename or ''):
        return jsonify({'error': 'Type de fichier non autorisé'}), 400

    upload_folder = current_app.config['UPLOAD_FOLDER']
    image, error = image_service.upload(file, diagnostic_id, upload_folder)
    if error:
        return jsonify({'error': error}), 400

    return jsonify(image.to_dict()), 201


@images_bp.route('/<int:image_id>', methods=['GET'])
@jwt_required()
def get_image(image_id):
    image = image_service.get_by_id(image_id)
    if not image:
        return jsonify({'error': 'Image introuvable'}), 404

    thumbnail = request.args.get('thumbnail', 'false').lower() == 'true'
    file_path = image.thumbnail_path if (thumbnail and image.thumbnail_path) else image.path

    return send_file(file_path, mimetype=image.mime_type)


@images_bp.route('/diagnostic/<int:diagnostic_id>', methods=['GET'])
@jwt_required()
def get_diagnostic_images(diagnostic_id):
    images = image_service.get_by_diagnostic(diagnostic_id)
    return jsonify({'images': [img.to_dict() for img in images]}), 200


@images_bp.route('/scan/<int:capture_id>/original', methods=['GET'])
@jwt_optional
def get_scan_original(capture_id):
    from app.models.scan_session import ScanCapture
    capture = ScanCapture.query.get(capture_id)
    if not capture or not capture.original_path:
        return jsonify({'error': 'Capture introuvable'}), 404
    if not os.path.exists(capture.original_path):
        return jsonify({'error': 'Fichier image introuvable'}), 404
    return send_file(capture.original_path, mimetype='image/jpeg')


@images_bp.route('/scan/<int:capture_id>/enhanced', methods=['GET'])
@jwt_optional
def get_scan_enhanced(capture_id):
    from app.models.scan_session import ScanCapture
    capture = ScanCapture.query.get(capture_id)
    if not capture or not capture.enhanced_path:
        return jsonify({'error': 'Image améliorée introuvable'}), 404
    if not os.path.exists(capture.enhanced_path):
        return jsonify({'error': 'Fichier image introuvable'}), 404
    return send_file(capture.enhanced_path, mimetype='image/jpeg')


@images_bp.route('/scan/<int:capture_id>/thumbnail', methods=['GET'])
@jwt_optional
def get_scan_thumbnail(capture_id):
    from app.models.scan_session import ScanCapture
    capture = ScanCapture.query.get(capture_id)
    if not capture or not capture.thumbnail_path:
        return jsonify({'error': 'Miniature introuvable'}), 404
    if not os.path.exists(capture.thumbnail_path):
        return jsonify({'error': 'Fichier image introuvable'}), 404
    return send_file(capture.thumbnail_path, mimetype='image/jpeg')


@images_bp.route('/scan/<int:capture_id>/mask', methods=['GET'])
@jwt_optional
def get_scan_mask(capture_id):
    from app.models.scan_session import ScanResult
    result = ScanResult.query.filter_by(capture_id=capture_id).first()
    if not result or not result.segmentation_mask_path:
        return jsonify({'error': 'Masque introuvable'}), 404
    if not os.path.exists(result.segmentation_mask_path):
        return jsonify({'error': 'Fichier masque introuvable'}), 404
    return send_file(result.segmentation_mask_path, mimetype='image/png')


@images_bp.route('/scan/<int:capture_id>/gradcam', methods=['GET'])
@jwt_optional
def get_scan_gradcam(capture_id):
    from app.models.scan_session import ScanResult
    result = ScanResult.query.filter_by(capture_id=capture_id).first()
    if not result or not result.gradcam_path:
        return jsonify({'error': 'GradCAM introuvable'}), 404
    if not os.path.exists(result.gradcam_path):
        return jsonify({'error': 'Fichier GradCAM introuvable'}), 404
    return send_file(result.gradcam_path, mimetype='image/png')
