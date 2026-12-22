import re

from flask import request
from marshmallow import EXCLUDE, Schema, ValidationError, fields, validate

from .errors import ApiError

YOUTUBE = re.compile(r"^https?://(www\.)?(youtube\.com|youtu\.be|youtube-nocookie\.com)/", re.I)


class Base(Schema):
    class Meta:
        unknown = EXCLUDE


class RegisterSchema(Base):
    first_name = fields.Str(required=True, validate=validate.Length(1, 80))
    last_name = fields.Str(required=True, validate=validate.Length(1, 80))
    age = fields.Int(required=True, validate=validate.Range(5, 19))
    grade = fields.Int(required=True, validate=validate.Range(1, 12))
    email = fields.Email(required=True, validate=validate.Length(max=254))
    password = fields.Str(required=True, validate=validate.Length(8, 128))


class LoginSchema(Base):
    email = fields.Email(required=True)
    password = fields.Str(required=True)


class GradeSchema(Base):
    score = fields.Float(allow_none=True, validate=validate.Range(0, 1000))
    comment = fields.Str(allow_none=True, validate=validate.Length(max=2000))


class SettingsSchema(Base):
    video_url = fields.Str(allow_none=True, validate=validate.Regexp(YOUTUBE, error="Must be a YouTube link"))
    results_published = fields.Bool()


class ContactSchema(Base):
    name = fields.Str(required=True, validate=validate.Length(1, 120))
    email = fields.Email(required=True)
    message = fields.Str(required=True, validate=validate.Length(1, 5000))


def load(schema):
    """Validate the JSON body; raise a 422 ApiError on failure."""
    try:
        return schema.load(request.get_json(silent=True) or {})
    except ValidationError as e:
        raise ApiError(422, "validation_error", "Invalid input", e.messages)
