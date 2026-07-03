from marshmallow import Schema, fields, validate, validates, ValidationError, pre_load
from datetime import date


class PatientSchema(Schema):
    @pre_load
    def empty_strings_to_none(self, data, **kwargs):
        for key in ['genre', 'telephone', 'email', 'adresse', 'groupe_sanguin', 'profession', 'notes']:
            if key in data and data[key] == '':
                data[key] = None
        return data
    nom = fields.String(required=True, validate=validate.Length(min=1, max=100))
    prenom = fields.String(required=True, validate=validate.Length(min=1, max=100))
    date_naissance = fields.Date(required=True)
    genre = fields.String(allow_none=True, validate=validate.OneOf(['M', 'F', 'Autre']))
    telephone = fields.String(allow_none=True, validate=validate.Length(max=20))
    email = fields.Email(allow_none=True, allow_blank=True, validate=validate.Length(max=120))
    adresse = fields.String(allow_none=True)
    groupe_sanguin = fields.String(allow_none=True, validate=validate.OneOf(['A+', 'A-', 'B+', 'B-', 'AB+', 'AB-', 'O+', 'O-']))
    profession = fields.String(allow_none=True, validate=validate.Length(max=100))
    notes = fields.String(allow_none=True)

    @validates('date_naissance')
    def validate_date(self, value):
        if value > date.today():
            raise ValidationError('La date de naissance ne peut pas être dans le futur')


class MedicalRecordSchema(Schema):
    allergies = fields.String(allow_none=True)
    antecedents_medicaux = fields.String(allow_none=True)
    traitements_en_cours = fields.String(allow_none=True)
    medicaments = fields.String(allow_none=True)
    habitudes = fields.String(allow_none=True)
    notes = fields.String(allow_none=True)
