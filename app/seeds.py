"""Seed database with initial data."""
from app.extensions import db
from app.models.user import User


def seed_all():
    _ensure_admin()


def _ensure_admin():
    admin = User.query.filter_by(email='admin@gmail.com').first()
    if admin:
        if not admin.password_hash or not admin.check_password('Admin'):
            admin.set_password('Admin')
        if admin.role != 'admin':
            admin.role = 'admin'
        db.session.commit()
        return

    admin = User(
        email='admin@gmail.com',
        full_name='Admin',
        role='admin',
        is_active=True,
    )
    admin.set_password('Admin')
    db.session.add(admin)
    db.session.commit()
