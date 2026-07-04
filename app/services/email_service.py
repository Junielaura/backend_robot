import logging
import os
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart

logger = logging.getLogger(__name__)

SMTP_HOST = os.environ.get('SMTP_HOST', 'smtp.gmail.com')
SMTP_PORT = int(os.environ.get('SMTP_PORT', 587))
SMTP_USER = os.environ.get('SMTP_USER', '')
SMTP_PASSWORD = os.environ.get('SMTP_PASSWORD', '')
SMTP_FROM = os.environ.get('SMTP_FROM', 'noreply@dental-ai.com')


def send_email(recipient: str, subject: str, body: str, html: str = None):
    if not SMTP_USER or not SMTP_PASSWORD:
        logger.info('SMTP not configured. Skipping email to %s: %s', recipient, subject)
        logger.info('Email body: %s', body[:200])
        return

    msg = MIMEMultipart('alternative')
    msg['Subject'] = subject
    msg['From'] = SMTP_FROM
    msg['To'] = recipient

    msg.attach(MIMEText(body, 'plain'))
    if html:
        msg.attach(MIMEText(html, 'html'))

    try:
        with smtplib.SMTP(SMTP_HOST, SMTP_PORT) as server:
            server.starttls()
            server.login(SMTP_USER, SMTP_PASSWORD)
            server.send_message(msg)
        logger.info('Email sent to %s: %s', recipient, subject)
    except Exception as exc:
        logger.error('Failed to send email to %s: %s', recipient, exc)
        raise
