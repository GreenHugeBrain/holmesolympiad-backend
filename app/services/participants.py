from flask import current_app

from ..extensions import db
from ..models import Submission


def issue_code(participant):
    """Sequential, unique, human-friendly code (HO-0101, HO-0102, ...). Idempotent."""
    if not participant.code:
        participant.code = f"{current_app.config['CODE_PREFIX']}{participant.id + 100:04d}"
    return participant.code


def get_or_create_submission(participant):
    if not participant.submission:
        db.session.add(Submission(participant=participant))
        db.session.flush()
    return participant.submission
