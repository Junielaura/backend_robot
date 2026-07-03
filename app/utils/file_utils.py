import os
import uuid


def generate_filename(original_name: str) -> str:
    ext = original_name.rsplit('.', 1)[1].lower() if '.' in original_name else 'jpg'
    return f"{uuid.uuid4().hex}.{ext}"


def ensure_dir(path: str) -> str:
    os.makedirs(path, exist_ok=True)
    return path


def get_file_size_mb(path: str) -> float:
    return os.path.getsize(path) / (1024 * 1024)
