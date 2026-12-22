from ..extensions import db
from .base import TimestampMixin


class Submission(TimestampMixin, db.Model):
    __tablename__ = "submissions"
    id = db.Column(db.Integer, primary_key=True)
    participant_id = db.Column(db.Integer, db.ForeignKey("participants.id", ondelete="CASCADE"), unique=True, nullable=False)
    storage_name = db.Column(db.String(64))  # scanned PDF on disk (never served publicly)
    size_bytes = db.Column(db.Integer)
    score = db.Column(db.Float)
    comment = db.Column(db.Text)
    graded_at = db.Column(db.DateTime(timezone=True))
    participant = db.relationship("Participant", back_populates="submission")
