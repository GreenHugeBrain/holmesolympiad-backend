from flask import g, send_from_directory
from flask_restful import Resource

from ..errors import ApiError
from ..security import student_required
from ..services import settings, storage
from . import api


def _published_submission():
    s = g.user.participant.submission
    return settings.results_published(), s


class ResultResource(Resource):
    method_decorators = [student_required]

    def get(self):
        published, s = _published_submission()
        data = {"published": published, "available": False}
        if published and s and (s.score is not None or s.storage_name):
            data.update(available=True, score=s.score, comment=s.comment, has_file=bool(s.storage_name),
                        file_url="/api/v1/me/result/file")
        return data


class ResultFileResource(Resource):
    """Owner-only PDF. Fetch it with the Authorization header and show it via a blob URL."""
    method_decorators = [student_required]

    def get(self):
        published, s = _published_submission()
        if not (published and s and s.storage_name):
            raise ApiError(404, "not_available", "Your paper is not available yet")
        path = storage.scan_path(s.storage_name)
        return send_from_directory(path.parent, path.name, mimetype="application/pdf")


api.add_resource(ResultResource, "/me/result")
api.add_resource(ResultFileResource, "/me/result/file")
