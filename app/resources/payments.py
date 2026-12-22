from flask import current_app, g, request
from flask_restful import Resource

from ..errors import ApiError
from ..extensions import db
from ..models import Participant, Payment
from ..security import student_required
from ..serializers import participant_dict, payment_dict
from ..services import payments as pay
from ..services.payments import PaymentEvent
from . import api


class CheckoutResource(Resource):
    """Start (or resume) payment for the logged-in participant."""
    method_decorators = [student_required]

    def post(self):
        payment = pay.create_checkout(g.user.participant)
        db.session.commit()
        return {"payment": payment_dict(payment), "participant": participant_dict(g.user.participant)}, 201


class WebhookResource(Resource):
    """Called by the bank/gateway. Authenticated by signature, idempotent."""

    def post(self, provider):
        event = pay.get_provider(provider).parse_webhook(request)
        pay.apply_event(event)
        return {"ok": True}


class MockCompleteResource(Resource):
    """Dev only: simulates a successful bank payment for the user's own payment."""
    method_decorators = [student_required]

    def post(self, reference):
        if current_app.config["PAYMENT_PROVIDER"] != "mock":
            raise ApiError(404, "not_found", "Not found")
        payment = (Payment.query.join(Participant).filter(Payment.reference == reference,
                   Participant.user_id == g.user.id).first())
        if not payment:
            raise ApiError(404, "payment_not_found", "Payment not found")
        payment = pay.apply_event(PaymentEvent(reference, "paid"))
        return {"payment": payment_dict(payment), "participant": participant_dict(payment.participant)}


api.add_resource(CheckoutResource, "/payments/checkout")
api.add_resource(WebhookResource, "/payments/webhook/<string:provider>")
api.add_resource(MockCompleteResource, "/payments/mock/<string:reference>/complete")
