import logging
from app.celery_app import celery_app
from app.services.notification_service import NotificationService

logger = logging.getLogger(__name__)


@celery_app.task(bind=True, max_retries=3, default_retry_delay=60)
def notify_diagnostic_result(self, patient_name, user_id, diagnostic_id):
    from app.models.user import User
    from app.extensions import db
    user = db.session.get(User, user_id)
    if not user:
        logger.warning('User %s not found for notification', user_id)
        return
    NotificationService.notify_diagnostic_result(patient_name, user, diagnostic_id)


@celery_app.task(bind=True, max_retries=3, default_retry_delay=60)
def notify_diagnostic_created(self, patient_name, user_id, diagnostic_id):
    from app.models.user import User
    from app.extensions import db
    user = db.session.get(User, user_id)
    if not user:
        logger.warning('User %s not found for notification', user_id)
        return
    NotificationService.notify_diagnostic_created(patient_name, user, diagnostic_id)


@celery_app.task(bind=True, max_retries=3, default_retry_delay=60)
def notify_report_ready(self, patient_name, user_id, report_id):
    from app.models.user import User
    from app.extensions import db
    user = db.session.get(User, user_id)
    if not user:
        logger.warning('User %s not found for notification', user_id)
        return
    NotificationService.notify_report_ready(patient_name, user, report_id)
