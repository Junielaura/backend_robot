from typing import List
from app.models.report import Report
from app.repositories.base import BaseRepository


class ReportRepository(BaseRepository):
    def __init__(self):
        super().__init__(Report)

    def get_by_diagnostic(self, diagnostic_id: int) -> List[Report]:
        return Report.query.filter_by(diagnostic_id=diagnostic_id).order_by(Report.created_at.desc()).all()
