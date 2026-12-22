from ..extensions import db
from .base import TimestampMixin


class PaymentStatus:
    PENDING = "pending"
    PAID = "paid"
    FAILED = "failed"
    REFUNDED = "refunded"


class Payment(TimestampMixin, db.Model):
    __tablename__ = "payments"
    id = db.Column(db.Integer, primary_key=True)
    participant_id = db.Column(db.Integer, db.ForeignKey("participants.id", ondelete="CASCADE"), nullable=False, index=True)
    provider = db.Column(db.String(32), nullable=False)
    reference = db.Column(db.String(64), unique=True, nullable=False, index=True)
    provider_payment_id = db.Column(db.String(128))
    checkout_url = db.Column(db.Text)
    amount_minor = db.Column(db.Integer, nullable=False)
    currency = db.Column(db.String(3), nullable=False, default="GEL")
    status = db.Column(db.String(16), nullable=False, default=PaymentStatus.PENDING, index=True)
    paid_at = db.Column(db.DateTime(timezone=True))
    participant = db.relationship("Participant", back_populates="payments")
