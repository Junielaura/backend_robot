from marshmallow import Schema, fields, validate, validates, ValidationError
from app.utils.security import validate_password_strength


class LoginSchema(Schema):
    email = fields.Email(required=True, validate=validate.Length(min=5, max=120))
    password = fields.String(required=True, validate=validate.Length(min=1, max=256))


class ForgotPasswordSchema(Schema):
    email = fields.Email(required=True, validate=validate.Length(min=5, max=120))


class ResetPasswordSchema(Schema):
    token = fields.String(required=True)
    password = fields.String(required=True, validate=validate.Length(min=8, max=128))

    @validates('password')
    def validate_password(self, value):
        valid, msg = validate_password_strength(value)
        if not valid:
            raise ValidationError(msg)


class CreateUserSchema(Schema):
    email = fields.Email(required=True, validate=validate.Length(min=5, max=120))
    password = fields.String(required=True, validate=validate.Length(min=8, max=128))
    full_name = fields.String(required=True, validate=validate.Length(min=2, max=150))
    role = fields.String(required=True, validate=validate.OneOf(['admin', 'dentiste', 'assistant']))
    phone = fields.String(allow_none=True, validate=validate.Length(max=20))


class RegisterSchema(Schema):
    email = fields.Email(required=True, validate=validate.Length(min=5, max=120))
    password = fields.String(required=True, validate=validate.Length(min=8, max=128))
    full_name = fields.String(required=True, validate=validate.Length(min=2, max=150))
    phone = fields.String(allow_none=True, validate=validate.Length(max=20))

    @validates('password')
    def validate_password(self, value):
        valid, msg = validate_password_strength(value)
        if not valid:
            raise ValidationError(msg)


class UpdateUserSchema(Schema):
    full_name = fields.String(validate=validate.Length(min=2, max=150))
    role = fields.String(validate=validate.OneOf(['admin', 'dentiste', 'assistant']))
    phone = fields.String(allow_none=True, validate=validate.Length(max=20))
    is_active = fields.Boolean()
