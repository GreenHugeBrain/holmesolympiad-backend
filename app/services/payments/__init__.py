import uuid

from flask import current_app

from ...errors import ApiError
from ...extensions import db
from ...models import Payment, PaymentStatus, utcnow
from ..participants import issue_code
from .base import PaymentEvent, PaymentProvider
from .mock import MockProvider

PROVIDERS = {"mock": MockProvider}  # register real gateways here (TBC, BOG, Flitt, ...)


def get_provider(name=None):
    name = name or current_app.config["PAYMENT_PROVIDER"]
    if name not in PROVIDERS:
        raise ApiError(404, "unknown_provider", "Unknown payment provider")
    return PROVIDERS[name]()


def mark_paid(payment):
    payment.status = PaymentStatus.PAID
    payment.paid_at = utcnow()
    issue_code(payment.participant)


def create_checkout(participant):
    """Create (or reuse the pending) payment for a participant; free events are confirmed instantly."""
    if participant.is_paid:
        raise ApiError(409, "already_paid", "Registration is already paid")
    provider = get_provider()
    payment = next((p for p in participant.payments if p.status == PaymentStatus.PENDING), None)
    if payment is None:
        payment = Payment(participant=participant, provider=provider.name, reference=uuid.uuid4().hex,
                          amount_minor=current_app.config["REGISTRATION_FEE_MINOR"],
                          currency=current_app.config["CURRENCY"])
        db.session.add(payment)
        db.session.flush()
    if payment.amount_minor <= 0:
        mark_paid(payment)
    elif not payment.checkout_url:
        payment.checkout_url = provider.create_checkout(payment)
    return payment


def apply_event(event: PaymentEvent):
    """Idempotently apply a provider event. Safe to call repeatedly."""
    payment = Payment.query.filter_by(reference=event.reference).with_for_update().first()
    if payment is None:
        raise ApiError(404, "payment_not_found", "Payment not found")
    if payment.status != PaymentStatus.PAID:
        payment.provider_payment_id = event.provider_payment_id or payment.provider_payment_id
        if event.status == "paid":
            mark_paid(payment)
        elif event.status == "failed":
            payment.status = PaymentStatus.FAILED
        db.session.commit()
    return payment
