from typing import List, Optional
from datetime import datetime, timedelta
from app.models.diagnostic import Diagnostic
from app.repositories.base import BaseRepository


class DiagnosticRepository(BaseRepository):
    def __init__(self):
        super().__init__(Diagnostic)

    def get_by_patient(self, patient_id: int, page: int = 1, per_page: int = 20) -> tuple:
        return self.get_all(page=page, per_page=per_page, patient_id=patient_id)

    def get_recent(self, limit: int = 10) -> List[Diagnostic]:
        return Diagnostic.query.order_by(Diagnostic.created_at.desc()).limit(limit).all()

    def get_stats(self) -> dict:
        total = self.count()
        en_attente = self.count(status='en_attente')
        confirme = self.count(status='confirme')
        rejete = self.count(status='rejete')
        today = datetime.utcnow().date()
        today_count = self.count(created_at=datetime(today.year, today.month, today.day))
        return {
            'total': total,
            'en_attente': en_attente,
            'confirme': confirme,
            'rejete': rejete,
            'aujourd_hui': today_count,
        }
