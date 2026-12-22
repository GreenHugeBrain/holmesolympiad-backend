from flask import Blueprint
from flask_restful import Api


class JsonApi(Api):
    def handle_error(self, e):
        raise e  # fall through to Flask's app-level handlers -> one uniform JSON error format


bp = Blueprint("api_v1", __name__, url_prefix="/api/v1")
api = JsonApi(bp)

from . import admin, auth, me, payments, public  # noqa: E402,F401  (registers the routes)
