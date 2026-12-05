import csv
import io
import re
from collections import Counter
from datetime import datetime, timedelta

from sqlalchemy import or_

from ..extensions import db
from ..models import Message, utcnow

CATEGORIES = [
    "General Inquiry", "Technical Support", "Business Partnership",
    "Suggestions", "Complaints", "Other",
]
EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]{2,}$")
LIMITS = {"name": 100, "email": 254, "subject": 150, "message": 2000}


def validate(data):
    clean = {k: str(data.get(k, "")).strip() for k in ("name", "email", "subject", "message", "category")}
    errors = {}
    for field, label in (("name", "Name"), ("email", "Email"), ("subject", "Subject"), ("message", "Message")):
        if not clean[field]:
            errors[field] = f"{label} is required."
        elif len(clean[field]) > LIMITS[field]:
            errors[field] = f"{label} must be at most {LIMITS[field]} characters."
    if "email" not in errors and not EMAIL_RE.match(clean["email"]):
        errors["email"] = "Enter a valid email address."
    if "message" not in errors and len(clean["message"]) < 10:
        errors["message"] = "Message must be at least 10 characters."
    if clean["category"] not in CATEGORIES:
        errors["category"] = "Choose a category."
    return clean, errors


def create_message(clean):
    """Store a message; a repeat of the same email+text within 2 minutes returns the original."""
    recent = utcnow() - timedelta(minutes=2)
    dup = Message.query.filter(
        Message.sender_email == clean["email"],
        Message.message_content == clean["message"],
        Message.created_at >= recent,
    ).first()
    if dup:
        return dup, False
    msg = Message(
        sender_name=clean["name"], sender_email=clean["email"], subject=clean["subject"],
        message_content=clean["message"], category=clean["category"],
    )
    db.session.add(msg)
    db.session.commit()
    return msg, True


def _day(s):
    try:
        return datetime.strptime(s, "%Y-%m-%d")
    except (TypeError, ValueError):
        return None


def apply_filters(query, args):
    q = (args.get("q") or "").strip()
    if q:
        like = f"%{q}%"
        query = query.filter(or_(Message.sender_name.ilike(like), Message.sender_email.ilike(like),
                                 Message.subject.ilike(like)))
    if args.get("category") in CATEGORIES:
        query = query.filter(Message.category == args["category"])
    if args.get("status") in Message.STATUSES:
        query = query.filter(Message.status == args["status"])
    if args.get("telegram") in Message.TG_STATUSES:
        query = query.filter(Message.telegram_status == args["telegram"])
    start, end = _day(args.get("date_from")), _day(args.get("date_to"))
    if start:
        query = query.filter(Message.created_at >= start)
    if end:
        query = query.filter(Message.created_at < end + timedelta(days=1))
    return query.order_by(Message.created_at.desc())


def stats():
    msgs = Message.query.with_entities(
        Message.created_at, Message.category, Message.status, Message.telegram_status).all()
    today = utcnow().date()
    days = [today - timedelta(days=i) for i in range(6, -1, -1)]
    per_day = Counter(m.created_at.date() for m in msgs)
    months, y, mo = [], today.year, today.month
    for _ in range(6):
        months.append((y, mo))
        mo -= 1
        if mo == 0:
            y, mo = y - 1, 12
    months.reverse()
    per_month = Counter((m.created_at.year, m.created_at.month) for m in msgs)
    return {
        "total": len(msgs),
        "today": per_day.get(today, 0),
        "unread": sum(m.status == "unread" for m in msgs),
        "week": sum(per_day.get(d, 0) for d in days),
        "daily": {"labels": [d.strftime("%a %d") for d in days], "values": [per_day.get(d, 0) for d in days]},
        "monthly": {"labels": [f"{y}-{m:02d}" for y, m in months], "values": [per_month.get(k, 0) for k in months]},
        "categories": {c: sum(m.category == c for m in msgs) for c in CATEGORIES},
        "status": {s: sum(m.status == s for m in msgs) for s in Message.STATUSES},
        "telegram": {s: sum(m.telegram_status == s for m in msgs) for s in Message.TG_STATUSES},
    }


def _safe(v):  # block spreadsheet formula injection in exports
    v = str(v)
    return "'" + v if v[:1] in "=+-@" else v


def to_csv(messages):
    buf = io.StringIO()
    w = csv.writer(buf)
    w.writerow(["id", "date_utc", "name", "email", "category", "subject", "message", "status", "telegram"])
    for m in messages:
        w.writerow([m.id, m.created_at.isoformat(sep=" ", timespec="seconds"), _safe(m.sender_name),
                    _safe(m.sender_email), m.category, _safe(m.subject), _safe(m.message_content),
                    m.status, m.telegram_status])
    return buf.getvalue()
