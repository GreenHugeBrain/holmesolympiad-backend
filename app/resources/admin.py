import csv
import io
import re
from collections import defaultdict
from pathlib import Path

from flask import Response, request
from flask_restful import Resource
from sqlalchemy import or_
from sqlalchemy.orm import contains_eager, joinedload, selectinload

from ..errors import ApiError
from ..extensions import db
from ..models import ContactMessage, Participant, Payment, PaymentStatus, User, utcnow
from ..schemas import GradeSchema, SettingsSchema, load
from ..security import admin_required
from ..serializers import iso, participant_dict
from ..services import settings, storage
from ..services.participants import get_or_create_submission
from . import api
from .common import paginate

CODE_RE = re.compile(r"^(HO-\d{4,})", re.I)


class AdminResource(Resource):
    method_decorators = [admin_required]


def _query():
    return (Participant.query.join(Participant.user)
            .options(contains_eager(Participant.user), joinedload(Participant.submission),
                     selectinload(Participant.payments)))


def _attach(participant, files):
    name, size = storage.save_scan(files)
    sub = get_or_create_submission(participant)
    old, sub.storage_name, sub.size_bytes = sub.storage_name, name, size
    db.session.flush()
    storage.delete_scan(old)


def _safe(v):  # neutralise CSV/Excel formula injection
    s = "" if v is None else str(v)
    return "'" + s if s and s[0] in "=+-@" else s


class ParticipantListResource(AdminResource):
    def get(self):
        q = _query()
        term = request.args.get("q", "").strip()
        if term:
            like = f"%{term}%"
            q = q.filter(or_(Participant.first_name.ilike(like), Participant.last_name.ilike(like),
                             Participant.code.ilike(like), User.email.ilike(like)))
        grade = request.args.get("grade", type=int)
        if grade:
            q = q.filter(Participant.grade == grade)
        paid = request.args.get("paid")
        if paid in ("true", "false"):
            cond = Participant.payments.any(Payment.status == PaymentStatus.PAID)
            q = q.filter(cond if paid == "true" else ~cond)
        return paginate(q.order_by(Participant.id.desc()), lambda p: participant_dict(p, admin=True))


class ParticipantResource(AdminResource):
    def get(self, pid):
        return participant_dict(db.get_or_404(Participant, pid), admin=True)


class GradeResource(AdminResource):
    def put(self, pid):
        participant = db.get_or_404(Participant, pid)
        data = load(GradeSchema())
        sub = get_or_create_submission(participant)
        for key, value in data.items():
            setattr(sub, key, value)
        sub.graded_at = utcnow()
        db.session.commit()
        return participant_dict(participant, admin=True)


class SubmissionUploadResource(AdminResource):
    """multipart/form-data, field `files`: one PDF or several images (merged into one PDF)."""

    def post(self, pid):
        participant = db.get_or_404(Participant, pid)
        _attach(participant, request.files.getlist("files") or request.files.getlist("file"))
        db.session.commit()
        return participant_dict(participant, admin=True)


class BulkUploadResource(AdminResource):
    """Upload many files at once; the participant code is read from the file name (HO-0147.pdf, HO-0147_2.jpg)."""

    def post(self):
        groups, unmatched, failed, matched = defaultdict(list), [], [], []
        for f in request.files.getlist("files"):
            m = CODE_RE.match(Path(f.filename or "").name)
            if m:
                groups[m.group(1).upper()].append(f)
            else:
                unmatched.append(f.filename)
        for code, files in groups.items():
            participant = Participant.query.filter_by(code=code).first()
            if not participant:
                unmatched.extend(f.filename for f in files)
                continue
            try:
                _attach(participant, sorted(files, key=lambda x: x.filename))
                matched.append(code)
            except ApiError as e:
                failed.append({"code": code, "error": e.data["error"]["message"]})
        db.session.commit()
        return {"matched": sorted(matched), "unmatched": unmatched, "failed": failed}


class ExportResource(AdminResource):
    def get(self):
        out = io.StringIO()
        w = csv.writer(out)
        w.writerow(["code", "first_name", "last_name", "age", "grade", "email", "paid", "score", "comment"])
        for p in _query().order_by(Participant.id):
            s = p.submission
            w.writerow([_safe(v) for v in (p.code, p.first_name, p.last_name, p.age, p.grade, p.user.email,
                                          p.is_paid, s.score if s else "", s.comment if s else "")])
        return Response(out.getvalue(), mimetype="text/csv",
                        headers={"Content-Disposition": "attachment; filename=participants.csv"})


class SettingsResource(AdminResource):
    def put(self):
        data = load(SettingsSchema())
        if "video_url" in data:
            settings.put("video_url", data["video_url"])
        if "results_published" in data:
            settings.put("results_published", "true" if data["results_published"] else "false")
        db.session.commit()
        return settings.public_payload()


class MessagesResource(AdminResource):
    def get(self):
        q = ContactMessage.query.order_by(ContactMessage.id.desc())
        return paginate(q, lambda m: {"id": m.id, "name": m.name, "email": m.email, "message": m.message,
                                      "created_at": iso(m.created_at)})


api.add_resource(ParticipantListResource, "/admin/participants")
api.add_resource(ExportResource, "/admin/participants/export")
api.add_resource(ParticipantResource, "/admin/participants/<int:pid>")
api.add_resource(GradeResource, "/admin/participants/<int:pid>/grade")
api.add_resource(SubmissionUploadResource, "/admin/participants/<int:pid>/submission")
api.add_resource(BulkUploadResource, "/admin/submissions/bulk")
api.add_resource(SettingsResource, "/admin/settings")
api.add_resource(MessagesResource, "/admin/messages")
