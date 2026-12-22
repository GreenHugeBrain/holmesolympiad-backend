from flask_restful import Resource

from ..extensions import db, limiter
from ..models import ContactMessage
from ..schemas import ContactSchema, load
from ..services import settings
from . import api


class PublicSettingsResource(Resource):
    def get(self):
        return settings.public_payload()


class ContactResource(Resource):
    decorators = [limiter.limit("5 per hour")]

    def post(self):
        data = load(ContactSchema())
        db.session.add(ContactMessage(**data))
        db.session.commit()
        return {"ok": True}, 201


api.add_resource(PublicSettingsResource, "/settings/public")
api.add_resource(ContactResource, "/contact")
