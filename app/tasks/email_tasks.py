import logging
from app.celery_app import celery_app

logger = logging.getLogger(__name__)


@celery_app.task(bind=True, max_retries=3, default_retry_delay=60)
def send_email_notification(self, recipient, subject, body, html=None):
    logger.info('Sending email to %s: %s', recipient, subject)
    try:
        from app.services.email_service import send_email
        send_email(recipient, subject, body, html)
    except Exception as exc:
        logger.error('Failed to send email to %s: %s', recipient, exc)
        raise self.retry(exc=exc)
