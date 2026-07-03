from marshmallow import Schema, fields


class ImageUploadSchema(Schema):
    diagnostic_id = fields.Integer(required=True)
