from typing import Optional, Tuple
from app.repositories import PatientRepository
from app.models.patient import Patient
from app.models.medical_record import MedicalRecord
from app.extensions import db


class PatientService:
    def __init__(self):
        self.repo = PatientRepository()

    def list(self, page: int = 1, per_page: int = 20, search: Optional[str] = None,
             sort_by: str = 'id', sort_order: str = 'desc') -> dict:
        if search:
            items, total = self.repo.search(search, page, per_page)
        else:
            items, total = self.repo.get_all(page, per_page, sort_by, sort_order)
        return {
            'items': [p.to_dict() for p in items],
            'total': total,
            'page': page,
            'per_page': per_page,
            'pages': (total + per_page - 1) // per_page if total > 0 else 0,
        }

    def get_by_id(self, patient_id: int) -> Optional[Patient]:
        return self.repo.get_by_id(patient_id)

    def create(self, data: dict, user_id: int) -> Tuple[Optional[Patient], Optional[str]]:
        patient = self.repo.create(
            nom=data['nom'].strip().upper(),
            prenom=data['prenom'].strip().capitalize(),
            date_naissance=data['date_naissance'],
            genre=data.get('genre'),
            telephone=data.get('telephone'),
            email=data.get('email'),
            adresse=data.get('adresse'),
            groupe_sanguin=data.get('groupe_sanguin'),
            profession=data.get('profession'),
            notes=data.get('notes'),
            created_by=user_id,
        )

        medical_record = MedicalRecord(patient_id=patient.id)
        db.session.add(medical_record)
        db.session.commit()

        return patient, None

    def update(self, patient_id: int, data: dict) -> Tuple[Optional[Patient], Optional[str]]:
        patient = self.repo.get_by_id(patient_id)
        if not patient:
            return None, 'Patient introuvable'
        patient = self.repo.update(patient, **data)
        return patient, None

    def delete(self, patient_id: int) -> Tuple[bool, Optional[str]]:
        patient = self.repo.get_by_id(patient_id)
        if not patient:
            return False, 'Patient introuvable'
        try:
            self.repo.delete(patient)
            return True, None
        except Exception as e:
            return False, str(e)

    def get_medical_record(self, patient_id: int) -> Optional[MedicalRecord]:
        return MedicalRecord.query.filter_by(patient_id=patient_id).first()

    def update_medical_record(self, patient_id: int, data: dict) -> Tuple[Optional[MedicalRecord], Optional[str]]:
        record = self.get_medical_record(patient_id)
        if not record:
            return None, 'Dossier médical introuvable'
        for key in ['allergies', 'antecedents_medicaux', 'traitements_en_cours',
                     'medicaments', 'habitudes', 'notes']:
            if key in data:
                setattr(record, key, data[key])
        db.session.commit()
        return record, None
