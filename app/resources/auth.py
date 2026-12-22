from flask import g
from flask_jwt_extended import create_access_token, create_refresh_token, get_jwt_identity, jwt_required
from flask_restful import Resource
from sqlalchemy.exc import IntegrityError

from ..errors import ApiError
from ..extensions import db, limiter
from ..models import Participant, Role, User
from ..schemas import LoginSchema, RegisterSchema, load
from ..security import login_required
from ..serializers import participant_dict, payment_dict, user_dict
from ..services import payments
from . import api


def _tokens(user):
    claims = {"role": user.role}
    return {"access_token": create_access_token(str(user.id), additional_claims=claims),
            "refresh_token": create_refresh_token(str(user.id), additional_claims=claims)}


class RegisterResource(Resource):
    decorators = [limiter.limit("10 per hour")]

    def post(self):
        data = load(RegisterSchema())
        email = data["email"].strip().lower()
        if User.query.filter_by(email=email).first():
            raise ApiError(409, "email_taken", "An account with this email already exists")
        user = User(email=email, role=Role.STUDENT)
        user.set_password(data["password"])
        participant = Participant(user=user, first_name=data["first_name"].strip(),
                                  last_name=data["last_name"].strip(), age=data["age"], grade=data["grade"])
        db.session.add(user)
        db.session.flush()
        payment = payments.create_checkout(participant)
        try:
            db.session.commit()
        except IntegrityError:
            db.session.rollback()
            raise ApiError(409, "email_taken", "An account with this email already exists")
        return {"user": user_dict(user), "participant": participant_dict(participant),
                "payment": payment_dict(payment), **_tokens(user)}, 201


class LoginResource(Resource):
    decorators = [limiter.limit("10 per minute")]

    def post(self):
        data = load(LoginSchema())
        user = User.query.filter_by(email=data["email"].strip().lower()).first()
        if not user or not user.is_active or not user.check_password(data["password"]):
            raise ApiError(401, "invalid_credentials", "Incorrect email or password")
        return {"user": user_dict(user), **_tokens(user)}


class RefreshResource(Resource):
    method_decorators = [jwt_required(refresh=True)]

    def post(self):
        user = db.session.get(User, int(get_jwt_identity()))
        if not user or not user.is_active:
            raise ApiError(401, "unauthorized", "Account not found or disabled")
        return {"access_token": create_access_token(str(user.id), additional_claims={"role": user.role})}


class MeResource(Resource):
    method_decorators = [login_required]

    def get(self):
        p = g.user.participant
        return {"user": user_dict(g.user), "participant": participant_dict(p) if p else None}


api.add_resource(RegisterResource, "/auth/register")
api.add_resource(LoginResource, "/auth/login")
api.add_resource(RefreshResource, "/auth/refresh")
api.add_resource(MeResource, "/auth/me")
