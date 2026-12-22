def iso(dt):
    return dt.isoformat() if dt else None


def user_dict(u):
    return {"id": u.id, "email": u.email, "role": u.role}


def participant_dict(p, admin=False):
    d = {"id": p.id, "code": p.code, "first_name": p.first_name, "last_name": p.last_name,
         "age": p.age, "grade": p.grade, "is_paid": p.is_paid, "created_at": iso(p.created_at)}
    if admin:
        s = p.submission
        d.update(email=p.user.email, has_scan=bool(s and s.storage_name),
                 score=s.score if s else None, comment=s.comment if s else None)
    return d


def payment_dict(pay):
    return {"reference": pay.reference, "provider": pay.provider, "status": pay.status,
            "amount_minor": pay.amount_minor, "currency": pay.currency,
            "checkout_url": pay.checkout_url, "paid_at": iso(pay.paid_at)}
