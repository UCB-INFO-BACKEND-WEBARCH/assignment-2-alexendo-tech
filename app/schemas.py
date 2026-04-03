import re
from marshmallow import Schema, fields, validate, validates, ValidationError, EXCLUDE


class TaskSchema(Schema):
    class Meta:
        unknown = EXCLUDE

    title = fields.Str(validate=validate.Length(min=1, max=100))
    description = fields.Str(validate=validate.Length(max=500), load_default=None, allow_none=True)
    completed = fields.Bool(load_default=None)
    due_date = fields.DateTime(format="iso", load_default=None, allow_none=True)
    category_id = fields.Int(load_default=None, allow_none=True)

    @validates("title")
    def validate_title(self, value, **kwargs):
        if not value.strip():
            raise ValidationError("Field cannot be blank.")


class CreateTaskSchema(TaskSchema):
    title = fields.Str(required=True, validate=validate.Length(min=1, max=100))


class CategorySchema(Schema):
    class Meta:
        unknown = EXCLUDE

    name = fields.Str(required=True, validate=validate.Length(min=1, max=50))
    color = fields.Str(load_default=None, allow_none=True)

    @validates("name")
    def validate_name(self, value, **kwargs):
        if not value.strip():
            raise ValidationError("Field cannot be blank.")

    @validates("color")
    def validate_color(self, value, **kwargs):
        if value is not None and not re.match(r"^#[0-9A-Fa-f]{6}$", value):
            raise ValidationError("Must be a valid hex color code (e.g., #FF5733).")