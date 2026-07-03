import os
import uuid
from werkzeug.utils import secure_filename
from PIL import Image, ImageOps
from typing import Optional, Tuple, BinaryIO
from app.repositories import ImageRepository
from app.models.diagnostic_image import DiagnosticImage


ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg', 'gif', 'bmp', 'webp'}
THUMBNAIL_SIZE = (300, 300)


class ImageService:
    def __init__(self):
        self.repo = ImageRepository()

    def allowed_file(self, filename: str) -> bool:
        return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

    def upload(self, file: BinaryIO, diagnostic_id: int, upload_folder: str) -> Tuple[Optional[DiagnosticImage], Optional[str]]:
        if not file:
            return None, 'Aucun fichier fourni'

        original_name = secure_filename(file.filename or 'image.jpg')
        if not original_name:
            return None, 'Nom de fichier invalide'

        ext = original_name.rsplit('.', 1)[1].lower() if '.' in original_name else 'jpg'
        if ext not in ALLOWED_EXTENSIONS:
            return None, f"Extension non autorisée. Autorisées: {', '.join(ALLOWED_EXTENSIONS)}"

        filename = f"{uuid.uuid4().hex}.{ext}"
        thumbnail_filename = f"thumb_{filename}"

        diagnostic_dir = os.path.join(upload_folder, str(diagnostic_id))
        os.makedirs(diagnostic_dir, exist_ok=True)

        file_path = os.path.join(diagnostic_dir, filename)
        file.save(file_path)

        file_size = os.path.getsize(file_path)

        thumbnail_path = None
        try:
            img = Image.open(file_path)
            img = ImageOps.exif_transpose(img)
            img.thumbnail(THUMBNAIL_SIZE, Image.Resampling.LANCZOS)
            thumbnail_path = os.path.join(diagnostic_dir, thumbnail_filename)
            img.save(thumbnail_path, optimize=True, quality=85)
        except Exception:
            thumbnail_path = None

        image = self.repo.create(
            diagnostic_id=diagnostic_id,
            filename=filename,
            original_name=original_name,
            path=file_path,
            thumbnail_path=thumbnail_path,
            mime_type=f'image/{ext}',
            size_bytes=file_size,
        )

        return image, None

    def get_by_diagnostic(self, diagnostic_id: int) -> list:
        return self.repo.get_by_diagnostic(diagnostic_id)

    def get_by_id(self, image_id: int) -> Optional[DiagnosticImage]:
        return self.repo.get_by_id(image_id)
