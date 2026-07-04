from marshmallow import Schema, fields, validate


class PaginationSchema(Schema):
    page = fields.Int(missing=1, validate=validate.Range(min=1))
    per_page = fields.Int(missing=20, validate=validate.Range(min=1, max=100))
    unread_only = fields.Bool(missing=False)
