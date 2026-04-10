"""
schemas.py — Marshmallow input validation schemas

Two schemas per model:
  - Full schema (used for responses / serializing to JSON)
  - Update schema (used for PUT — all fields optional)
"""

import re
from marshmallow import (
    Schema,
    fields,
    validate,
    validates,
    ValidationError,
)


# ── Category Schemas ──────────────────────────────────────────────────────────

class CategorySchema(Schema):
    id         = fields.Int(dump_only=True)
    name       = fields.Str(required=True, validate=validate.Length(min=1, max=50))
    color      = fields.Str(load_default=None, allow_none=True)
    task_count = fields.Int(dump_only=True)   # computed in Category.to_dict()

    @validates("color")
    def validate_color(self, value, **kwargs):
        """Hex color must match #RRGGBB — same idea as lab-3's reject_blank_name."""
        if value and not re.match(r'^#[0-9A-Fa-f]{6}$', value):
            raise ValidationError("Color must be a valid hex code like #FF5733.")


# ── Task Schemas ──────────────────────────────────────────────────────────────

class TaskSchema(Schema):
    """Used for POST (create) and for serializing task responses."""

    id          = fields.Int(dump_only=True)
    title       = fields.Str(required=True, validate=validate.Length(min=1, max=100))
    description = fields.Str(
        load_default=None,
        allow_none=True,
        validate=validate.Length(max=500),
    )
    completed   = fields.Bool(load_default=False)
    # fields.DateTime handles ISO 8601 parsing automatically
    due_date    = fields.DateTime(load_default=None, allow_none=True)
    category_id = fields.Int(load_default=None, allow_none=True)

    # Nested category object — only included when serializing responses
    category    = fields.Nested(CategorySchema, dump_only=True)

    created_at  = fields.DateTime(dump_only=True)
    updated_at  = fields.DateTime(dump_only=True)


class TaskUpdateSchema(Schema):
    """Used for PUT (update) — every field is optional."""

    title       = fields.Str(validate=validate.Length(min=1, max=100))
    description = fields.Str(allow_none=True, validate=validate.Length(max=500))
    completed   = fields.Bool()
    due_date    = fields.DateTime(allow_none=True)
    category_id = fields.Int(allow_none=True)
