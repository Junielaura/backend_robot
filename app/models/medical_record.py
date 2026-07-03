from datetime import datetime
from app.extensions import db


class MedicalRecord(db.Model):
    __tablename__ = 'medical_records'

    id = db.Column(db.Integer, primary_key=True)
    patient_id = db.Column(db.Integer, db.ForeignKey('patients.id'), nullable=False, unique=True)
    allergies = db.Column(db.Text, nullable=True)
    antecedents_medicaux = db.Column(db.Text, nullable=True)
    traitements_en_cours = db.Column(db.Text, nullable=True)
    medicaments = db.Column(db.Text, nullable=True)
    habitudes = db.Column(db.Text, nullable=True)
    notes = db.Column(db.Text, nullable=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)

    def to_dict(self):
        return {
            'id': self.id,
            'patient_id': self.patient_id,
            'allergies': self.allergies,
            'antecedents_medicaux': self.antecedents_medicaux,
            'traitements_en_cours': self.traitements_en_cours,
            'medicaments': self.medicaments,
            'habitudes': self.habitudes,
            'notes': self.notes,
            'created_at': self.created_at.isoformat(),
            'updated_at': self.updated_at.isoformat(),
        }

    def __repr__(self):
        return f'<MedicalRecord patient={self.patient_id}>'
