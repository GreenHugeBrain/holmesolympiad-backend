import hashlib
import hmac

from flask import current_app

from ...errors import ApiError
from .base import PaymentEvent, PaymentProvider


class MockProvider(PaymentProvider):
    """Development provider. Webhook body: {"reference","status"}, header X-Signature = HMAC-SHA256(body)."""
    name = "mock"

    def create_checkout(self, payment):
        return f"{current_app.config['FRONTEND_URL']}/pay/{payment.reference}"

    def parse_webhook(self, request):
        secret = current_app.config["PAYMENT_WEBHOOK_SECRET"].encode()
        expected = hmac.new(secret, request.get_data(), hashlib.sha256).hexdigest()
        if not hmac.compare_digest(request.headers.get("X-Signature", ""), expected):
            raise ApiError(401, "invalid_signature", "Invalid webhook signature")
        data = request.get_json(silent=True) or {}
        if not data.get("reference") or data.get("status") not in ("paid", "failed"):
            raise ApiError(400, "bad_webhook", "Malformed webhook payload")
        return PaymentEvent(data["reference"], data["status"], data.get("provider_payment_id"))
