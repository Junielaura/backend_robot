from typing import Optional, Tuple
from app.repositories import DiagnosticRepository, ImageRepository
from app.models.diagnostic import Diagnostic, DiagnosticStatus
from app.extensions import db


class DiagnosticService:
    def __init__(self):
        self.repo = DiagnosticRepository()
        self.image_repo = ImageRepository()

    def list(self, page: int = 1, per_page: int = 20, patient_id: Optional[int] = None,
             status: Optional[str] = None, sort_by: str = 'created_at',
             sort_order: str = 'desc') -> dict:
        filters = {}
        if patient_id:
            filters['patient_id'] = patient_id
        if status:
            filters['status'] = status
        items, total = self.repo.get_all(page, per_page, sort_by, sort_order, **filters)
        return {
            'items': [d.to_dict() for d in items],
            'total': total,
            'page': page,
            'per_page': per_page,
            'pages': (total + per_page - 1) // per_page if total > 0 else 0,
        }

    def get_by_id(self, diagnostic_id: int) -> Optional[Diagnostic]:
        return self.repo.get_by_id(diagnostic_id)

    def create(self, data: dict, dentiste_id: int) -> Tuple[Optional[Diagnostic], Optional[str]]:
        diagnostic = self.repo.create(
            patient_id=data['patient_id'],
            dentiste_id=dentiste_id,
            description=data.get('description', ''),
            notes=data.get('notes'),
        )
        return diagnostic, None

    def update(self, diagnostic_id: int, data: dict) -> Tuple[Optional[Diagnostic], Optional[str]]:
        diagnostic = self.repo.get_by_id(diagnostic_id)
        if not diagnostic:
            return None, 'Diagnostic introuvable'
        diagnostic = self.repo.update(diagnostic, **data)
        return diagnostic, None

    def update_ai_result(self, diagnostic_id: int, maladie: str, confidence: float,
                         ai_analysis: dict) -> Tuple[Optional[Diagnostic], Optional[str]]:
        diagnostic = self.repo.get_by_id(diagnostic_id)
        if not diagnostic:
            return None, 'Diagnostic introuvable'
        diagnostic = self.repo.update(
            diagnostic,
            maladie=maladie,
            confidence_score=confidence,
            ai_analysis_json=ai_analysis,
            status=DiagnosticStatus.EN_ATTENTE.value,
        )
        return diagnostic, None

    def get_stats(self) -> dict:
        return self.repo.get_stats()

    def get_recent(self, limit: int = 5) -> list:
        return self.repo.get_recent(limit)

    def delete(self, diagnostic_id: int) -> Tuple[bool, Optional[str]]:
        diagnostic = self.repo.get_by_id(diagnostic_id)
        if not diagnostic:
            return False, 'Diagnostic introuvable'
        try:
            self.repo.delete(diagnostic)
            return True, None
        except Exception as e:
            return False, str(e)
