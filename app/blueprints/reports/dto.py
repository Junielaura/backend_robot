from marshmallow import Schema, fields


class GenerateReportSchema(Schema):
    diagnostic_id = fields.Integer(required=True)
