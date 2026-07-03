import os
from datetime import datetime
from typing import Optional, Tuple
from flask import render_template
from app.repositories import ReportRepository
from app.models.report import Report
from app.services.diagnostic_service import DiagnosticService
from app.services.patient_service import PatientService


class ReportService:
    def __init__(self):
        self.repo = ReportRepository()
        self.diagnostic_service = DiagnosticService()
        self.patient_service = PatientService()

    def list(self, page: int = 1, per_page: int = 20) -> dict:
        items, total = self.repo.get_all(page, per_page, 'created_at', 'desc')
        return {
            'items': [r.to_dict() for r in items],
            'total': total,
            'page': page,
            'per_page': per_page,
            'pages': (total + per_page - 1) // per_page if total > 0 else 0,
        }

    def get_by_id(self, report_id: int) -> Optional[Report]:
        return self.repo.get_by_id(report_id)

    def generate_pdf(self, diagnostic_id: int, user_id: int,
                     upload_folder: str) -> Tuple[Optional[Report], Optional[str]]:
        diagnostic = self.diagnostic_service.get_by_id(diagnostic_id)
        if not diagnostic:
            return None, 'Diagnostic introuvable'

        patient = self.patient_service.get_by_id(diagnostic.patient_id)
        if not patient:
            return None, 'Patient introuvable'

        try:
            from weasyprint import HTML

            report_dir = os.path.join(upload_folder, 'reports')
            os.makedirs(report_dir, exist_ok=True)

            now = datetime.utcnow()
            filename = f"rapport_diagnostic_{diagnostic_id}_{now.strftime('%Y%m%d_%H%M%S')}.pdf"
            filepath = os.path.join(report_dir, filename)

            html_content = render_template(
                'reports/diagnostic_report.html',
                patient=patient,
                diagnostic=diagnostic,
                generated_at=now.strftime('%d/%m/%Y %H:%M'),
            )

            HTML(string=html_content).write_pdf(filepath)

            file_size = os.path.getsize(filepath)

            report = self.repo.create(
                diagnostic_id=diagnostic_id,
                title=f"Rapport de diagnostic #{diagnostic_id} - {patient.full_name}",
                generated_by=user_id,
                file_path=filepath,
                file_size=file_size,
            )

            return report, None

        except Exception as e:
            return None, f'Erreur lors de la génération du PDF: {str(e)}'
