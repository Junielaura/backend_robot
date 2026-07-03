from marshmallow import Schema, fields


class SensorDataSchema(Schema):
    session_id = fields.String(required=True)
    ph = fields.Float(allow_none=True)
    temperature = fields.Float(allow_none=True)
    distance = fields.Float(allow_none=True)
    pressure = fields.Float(allow_none=True)
