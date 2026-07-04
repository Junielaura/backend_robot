from datetime import datetime, timezone
from app.extensions import db


class Notification(db.Model):
    __tablename__ = 'notifications'

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id', ondelete='CASCADE'), nullable=False, index=True)
    type = db.Column(db.String(50), nullable=False)
    title = db.Column(db.String(255), nullable=False)
    message = db.Column(db.Text, nullable=False)
    link = db.Column(db.String(500))
    is_read = db.Column(db.Boolean, default=False, index=True)
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))
    read_at = db.Column(db.DateTime, nullable=True)

    user = db.relationship('User', backref=db.backref('notifications', lazy='dynamic'))

    def to_dict(self):
        return {
            'id': self.id,
            'user_id': self.user_id,
            'type': self.type,
            'title': self.title,
            'message': self.message,
            'link': self.link,
            'is_read': self.is_read,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'read_at': self.read_at.isoformat() if self.read_at else None,
        }

    def mark_read(self):
        self.is_read = True
        self.read_at = datetime.now(timezone.utc)

    NOTIFICATION_TYPES = {
        'diagnostic_created': 'Nouveau diagnostic créé',
        'diagnostic_analyzed': 'Analyse IA terminée',
        'diagnostic_shared': 'Diagnostic partagé',
        'patient_update': 'Mise à jour patient',
        'appointment_reminder': 'Rappel de rendez-vous',
        'system_alert': 'Alerte système',
        'report_ready': 'Rapport prêt',
    }
