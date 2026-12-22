from functools import wraps

from flask import g
from flask_jwt_extended import get_jwt_identity, verify_jwt_in_request

from .errors import ApiError
from .extensions import db
from .models import Role, User


def roles_required(*roles):
    """Require a valid access token whose user has one of `roles`; exposes `g.user`."""
    def deco(fn):
        @wraps(fn)
        def wrapper(*args, **kwargs):
            verify_jwt_in_request()
            user = db.session.get(User, int(get_jwt_identity()))
            if not user or not user.is_active:
                raise ApiError(401, "unauthorized", "Account not found or disabled")
            if user.role not in roles:
                raise ApiError(403, "forbidden", "You do not have access to this resource")
            g.user = user
            return fn(*args, **kwargs)
        return wrapper
    return deco


login_required = roles_required(Role.STUDENT, Role.ADMIN)
student_required = roles_required(Role.STUDENT)
admin_required = roles_required(Role.ADMIN)
