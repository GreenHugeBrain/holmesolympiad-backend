from ..extensions import db
from .base import TimestampMixin
from .payment import PaymentStatus


class Participant(TimestampMixin, db.Model):
    __tablename__ = "participants"
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id", ondelete="CASCADE"), unique=True, nullable=False)
    first_name = db.Column(db.String(80), nullable=False)
    last_name = db.Column(db.String(80), nullable=False)
    age = db.Column(db.SmallInteger, nullable=False)
    grade = db.Column(db.SmallInteger, nullable=False, index=True)
    code = db.Column(db.String(16), unique=True, index=True)  # issued after successful payment
    user = db.relationship("User", back_populates="participant")
    payments = db.relationship("Payment", back_populates="participant", order_by="Payment.id", cascade="all, delete-orphan")
    submission = db.relationship("Submission", back_populates="participant", uselist=False, cascade="all, delete-orphan")

    @property
    def is_paid(self):
        return any(p.status == PaymentStatus.PAID for p in self.payments)
