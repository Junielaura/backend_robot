from app.models.diagnostic_image import DiagnosticImage
from app.repositories.base import BaseRepository


class ImageRepository(BaseRepository):
    def __init__(self):
        super().__init__(DiagnosticImage)

    def get_by_diagnostic(self, diagnostic_id: int) -> list:
        return DiagnosticImage.query.filter_by(diagnostic_id=diagnostic_id).all()
