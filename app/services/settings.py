from ..extensions import db
from ..models import Setting


def get(key, default=None):
    row = db.session.get(Setting, key)
    return row.value if row and row.value is not None else default


def put(key, value):
    row = db.session.get(Setting, key) or Setting(key=key)
    row.value = value
    db.session.add(row)


def results_published():
    return get("results_published", "false") == "true"


def public_payload():
    from flask import current_app
    return {"video_url": get("video_url"), "results_published": results_published(),
            "registration_fee": {"amount_minor": current_app.config["REGISTRATION_FEE_MINOR"],
                                 "currency": current_app.config["CURRENCY"]}}
