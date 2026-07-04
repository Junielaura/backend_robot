"""Entry point for Celery worker.

Usage:
    celery -A celery_worker.celery worker -l info

For monitoring:
    celery -A celery_worker.celery flower --port=5555 -l info
"""
from app import create_app
from app.celery_app import celery_app as celery

app = create_app()
app.app_context().push()

if __name__ == '__main__':
    celery.start()
