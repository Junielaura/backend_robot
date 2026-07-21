from marshmallow import Schema, fields, validate


class DiagnosticCreateSchema(Schema):
    patient_id = fields.Integer(required=True)
    description = fields.String(allow_none=True)
    notes = fields.String(allow_none=True)


class DiagnosticUpdateSchema(Schema):
    description = fields.String(allow_none=True)
    maladie = fields.String(allow_none=True, validate=validate.Length(max=200))
    status = fields.String(allow_none=True, validate=validate.OneOf(['en_attente', 'confirme', 'rejete']))
    notes = fields.String(allow_none=True)
    confidence_score = fields.Float(allow_none=True)
