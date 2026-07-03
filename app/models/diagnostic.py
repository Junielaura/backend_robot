import enum
from datetime import datetime
from app.extensions import db


class DiagnosticStatus(str, enum.Enum):
    EN_ATTENTE = 'en_attente'
    CONFIRME = 'confirme'
    REJETE = 'rejete'


class Diagnostic(db.Model):
    __tablename__ = 'diagnostics'

    id = db.Column(db.Integer, primary_key=True)
    patient_id = db.Column(db.Integer, db.ForeignKey('patients.id'), nullable=False, index=True)
    dentiste_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    maladie = db.Column(db.String(200), nullable=True)
    description = db.Column(db.Text, nullable=True)
    confidence_score = db.Column(db.Float, nullable=True)
    status = db.Column(db.String(20), nullable=False, default=DiagnosticStatus.EN_ATTENTE.value)
    ai_analysis_json = db.Column(db.JSON, nullable=True)
    notes = db.Column(db.Text, nullable=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)

    images = db.relationship('DiagnosticImage', backref='diagnostic', lazy='dynamic', cascade='all, delete-orphan')
    reports = db.relationship('Report', backref='diagnostic', lazy='dynamic', cascade='all, delete-orphan')

    def to_dict(self):
        return {
            'id': self.id,
            'patient_id': self.patient_id,
            'dentiste_id': self.dentiste_id,
            'maladie': self.maladie,
            'description': self.description,
            'confidence_score': self.confidence_score,
            'status': self.status,
            'ai_analysis_json': self.ai_analysis_json,
            'notes': self.notes,
            'created_at': self.created_at.isoformat(),
            'updated_at': self.updated_at.isoformat(),
        }

    def __repr__(self):
        return f'<Diagnostic {self.id} patient={self.patient_id} status={self.status}>'
