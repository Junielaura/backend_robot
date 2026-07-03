from marshmallow import Schema, fields, validate


class CreateUserSchema(Schema):
    email = fields.Email(required=True)
    password = fields.String(required=True, validate=validate.Length(min=8, max=128))
    full_name = fields.String(required=True, validate=validate.Length(min=2, max=150))
    role = fields.String(required=True, validate=validate.OneOf(['admin', 'dentiste', 'assistant']))
    phone = fields.String(allow_none=True, validate=validate.Length(max=20))


class UpdateUserSchema(Schema):
    full_name = fields.String(validate=validate.Length(min=2, max=150))
    role = fields.String(validate=validate.OneOf(['admin', 'dentiste', 'assistant']))
    phone = fields.String(allow_none=True, validate=validate.Length(max=20))
    is_active = fields.Boolean()
    password = fields.String(validate=validate.Length(min=8, max=128))
