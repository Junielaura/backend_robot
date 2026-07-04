"""Seed database with initial data."""
from app.extensions import db
from app.models.user import User
from werkzeug.security import generate_password_hash


def seed_all():
    _ensure_admin()


def _ensure_admin():
    existing = User.query.filter_by(email='admin@gmail.com').first()
    if existing:
        return

    admin = User(
        email='admin@gmail.com',
        password=generate_password_hash('Admin'),
        full_name='Admin',
        role='admin',
        is_active=True,
    )
    db.session.add(admin)
    db.session.commit()
