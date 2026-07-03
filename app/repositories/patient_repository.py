from typing import List, Optional
from app.models.patient import Patient
from app.repositories.base import BaseRepository


class PatientRepository(BaseRepository):
    def __init__(self):
        super().__init__(Patient)

    def search(self, query: str, page: int = 1, per_page: int = 20) -> tuple:
        q = f'%{query}%'
        patients = Patient.query.filter(
            Patient.nom.ilike(q) | Patient.prenom.ilike(q) | Patient.email.ilike(q) | Patient.telephone.ilike(q)
        ).order_by(Patient.nom.asc()).offset((page - 1) * per_page).limit(per_page).all()
        total = Patient.query.filter(
            Patient.nom.ilike(q) | Patient.prenom.ilike(q) | Patient.email.ilike(q) | Patient.telephone.ilike(q)
        ).count()
        return patients, total
