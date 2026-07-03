from datetime import datetime, date
from app.extensions import db


class Patient(db.Model):
    __tablename__ = 'patients'

    id = db.Column(db.Integer, primary_key=True)
    nom = db.Column(db.String(100), nullable=False, index=True)
    prenom = db.Column(db.String(100), nullable=False, index=True)
    date_naissance = db.Column(db.Date, nullable=False)
    genre = db.Column(db.String(10), nullable=True)
    telephone = db.Column(db.String(20), nullable=True)
    email = db.Column(db.String(120), nullable=True)
    adresse = db.Column(db.Text, nullable=True)
    groupe_sanguin = db.Column(db.String(5), nullable=True)
    profession = db.Column(db.String(100), nullable=True)
    notes = db.Column(db.Text, nullable=True)
    created_by = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)

    medical_record = db.relationship('MedicalRecord', backref='patient', uselist=False, cascade='all, delete-orphan')
    diagnostics = db.relationship('Diagnostic', backref='patient', lazy='dynamic', cascade='all, delete-orphan')

    @property
    def age(self):
        today = date.today()
        return today.year - self.date_naissance.year - (
            (today.month, today.day) < (self.date_naissance.month, self.date_naissance.day)
        )

    @property
    def full_name(self):
        return f"{self.nom} {self.prenom}".strip()

    def to_dict(self):
        return {
            'id': self.id,
            'nom': self.nom,
            'prenom': self.prenom,
            'full_name': self.full_name,
            'date_naissance': self.date_naissance.isoformat(),
            'age': self.age,
            'genre': self.genre,
            'telephone': self.telephone,
            'email': self.email,
            'adresse': self.adresse,
            'groupe_sanguin': self.groupe_sanguin,
            'profession': self.profession,
            'notes': self.notes,
            'created_by': self.created_by,
            'created_at': self.created_at.isoformat(),
            'updated_at': self.updated_at.isoformat(),
        }

    def __repr__(self):
        return f'<Patient {self.full_name}>'
