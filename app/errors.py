"""Uniform JSON errors: {"error": {"code", "message", "details"?}}."""
from flask import jsonify
from werkzeug.exceptions import HTTPException

from .extensions import jwt


class ApiError(HTTPException):
    def __init__(self, status, code, message, details=None):
        super().__init__(description=message)
        self.code = status
        body = {"code": code, "message": message}
        if details:
            body["details"] = details
        self.data = {"error": body}


def _err(status, code, message):
    return jsonify(error={"code": code, "message": message}), status


@jwt.unauthorized_loader
def _missing_token(reason):
    return _err(401, "unauthorized", "Authentication required")


@jwt.invalid_token_loader
def _invalid_token(reason):
    return _err(401, "invalid_token", "Invalid token")


@jwt.expired_token_loader
def _expired_token(header, payload):
    return _err(401, "token_expired", "Token has expired")


def register_error_handlers(app):
    @app.errorhandler(HTTPException)
    def _http(e):
        data = getattr(e, "data", None) or {"error": {"code": e.name.lower().replace(" ", "_"), "message": e.description}}
        return jsonify(data), e.code

    @app.errorhandler(Exception)
    def _unhandled(e):
        app.logger.exception("Unhandled error")
        return _err(500, "internal_error", "Internal server error")
