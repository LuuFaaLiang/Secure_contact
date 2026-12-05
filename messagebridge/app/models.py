from datetime import datetime, timezone

from werkzeug.security import check_password_hash, generate_password_hash

from .extensions import db


def utcnow():
    return datetime.now(timezone.utc).replace(tzinfo=None)


class Admin(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(50), unique=True, nullable=False)
    password_hash = db.Column(db.String(255), nullable=False)
    created_at = db.Column(db.DateTime, default=utcnow, nullable=False)

    def set_password(self, password):
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        return check_password_hash(self.password_hash, password)


class Message(db.Model):
    STATUSES = ("unread", "read", "resolved")
    TG_STATUSES = ("pending", "sent", "failed")

    id = db.Column(db.Integer, primary_key=True)
    sender_name = db.Column(db.String(100), nullable=False)
    sender_email = db.Column(db.String(254), nullable=False, index=True)
    subject = db.Column(db.String(150), nullable=False)
    message_content = db.Column(db.Text, nullable=False)
    category = db.Column(db.String(40), nullable=False, index=True)
    status = db.Column(db.String(10), default="unread", nullable=False, index=True)
    telegram_status = db.Column(db.String(10), default="pending", nullable=False)
    telegram_error = db.Column(db.String(200))
    created_at = db.Column(db.DateTime, default=utcnow, nullable=False, index=True)
    updated_at = db.Column(db.DateTime, default=utcnow, onupdate=utcnow, nullable=False)

    __table_args__ = (
        db.CheckConstraint("status in ('unread','read','resolved')", name="ck_message_status"),
        db.CheckConstraint("telegram_status in ('pending','sent','failed')", name="ck_message_tg"),
    )
