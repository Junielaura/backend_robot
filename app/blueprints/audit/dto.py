from marshmallow import Schema, fields, validate


class AuditLogFilterSchema(Schema):
    page = fields.Integer(missing=1)
    per_page = fields.Integer(missing=20, validate=validate.Range(max=100))
    action = fields.String(allow_none=True)
    entity_type = fields.String(allow_none=True)
    user_id = fields.Integer(allow_none=True)
