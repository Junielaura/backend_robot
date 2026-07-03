from app.services.auth_service import AuthService
from app.services.patient_service import PatientService
from app.services.diagnostic_service import DiagnosticService
from app.services.sensor_service import SensorService
from app.services.image_service import ImageService
from app.services.report_service import ReportService
from app.services.ai_service import AIService
from app.services.audit_service import AuditService

auth_service = AuthService()
patient_service = PatientService()
diagnostic_service = DiagnosticService()
sensor_service = SensorService()
image_service = ImageService()
report_service = ReportService()
ai_service = AIService()
audit_service = AuditService()

__all__ = [
    'auth_service',
    'patient_service',
    'diagnostic_service',
    'sensor_service',
    'image_service',
    'report_service',
    'ai_service',
    'audit_service',
]
