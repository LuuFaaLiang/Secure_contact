from unittest.mock import MagicMock, patch

import requests

from app.extensions import db
from app.models import Message
from app.services import messages as svc
from app.services import telegram
from tests.conftest import GOOD


def tg_ok():
    r = MagicMock(status_code=200)
    r.json.return_value = {"ok": True}
    return r


# ---- validation ----
def test_validate_accepts_good_data():
    assert svc.validate(GOOD)[1] == {}


def test_validate_rejects_bad_data():
    _, errors = svc.validate({"name": "", "email": "nope", "subject": "x", "message": "short", "category": "Hax"})
    assert set(errors) == {"name", "email", "message", "category"}


def test_validate_length_limit():
    _, errors = svc.validate({**GOOD, "subject": "x" * 151})
    assert "subject" in errors


# ---- API ----
@patch("app.services.telegram.requests.post", return_value=tg_ok())
def test_submit_stores_and_notifies(post, client, app):
    r = client.post("/api/messages", json=GOOD)
    assert r.status_code == 201 and r.json["ok"]
    m = Message.query.one()
    assert m.telegram_status == "sent" and m.status == "unread"
    assert "NEW CONTACT MESSAGE" in post.call_args.kwargs["json"]["text"]


def test_submit_invalid_returns_422(client):
    r = client.post("/api/messages", json={**GOOD, "email": "bad"})
    assert r.status_code == 422 and "email" in r.json["errors"]


def test_submit_non_json(client):
    assert client.post("/api/messages", data="x").status_code == 400


@patch("app.services.telegram.requests.post", return_value=tg_ok())
def test_honeypot_discards_spam(post, client):
    r = client.post("/api/messages", json={**GOOD, "website": "http://spam"})
    assert r.json["ok"] and Message.query.count() == 0 and not post.called


@patch("app.services.telegram.requests.post", return_value=tg_ok())
def test_duplicate_submission_stored_once(post, client):
    client.post("/api/messages", json=GOOD)
    client.post("/api/messages", json=GOOD)
    assert Message.query.count() == 1 and post.call_count == 1


@patch("app.services.telegram.requests.post", side_effect=requests.ConnectionError("https://api.telegram.org/bot123:TEST"))
def test_telegram_outage_still_stores_message(post, client):
    r = client.post("/api/messages", json=GOOD)
    assert r.status_code == 201
    m = Message.query.one()
    assert m.telegram_status == "failed" and "123:TEST" not in (m.telegram_error or "")


# ---- telegram service ----
def test_telegram_api_error_reported(app):
    bad = MagicMock(status_code=400)
    bad.json.return_value = {"ok": False, "description": "chat not found"}
    with patch("app.services.telegram.requests.post", return_value=bad):
        assert telegram.send_text("hi") == (False, "chat not found")


def test_telegram_not_configured(app):
    app.config["TELEGRAM_BOT_TOKEN"] = ""
    assert telegram.send_text("hi")[0] is False


def test_telegram_escapes_html(app):
    m = Message(sender_name="<b>x</b>", sender_email="a@b.co", subject="s", message_content="m" * 12,
                category="Other", created_at=__import__("datetime").datetime(2026, 1, 1))
    assert "<b>x</b>" not in telegram.format_message(m)


# ---- database ----
def test_message_defaults_and_constraint(app):
    m = Message(sender_name="a", sender_email="a@b.co", subject="s", message_content="m", category="Other")
    db.session.add(m); db.session.commit()
    assert m.status == "unread" and m.created_at and m.telegram_status == "pending"


# ---- auth ----
def test_admin_requires_login(client):
    for url in ("/admin/", "/admin/messages", "/admin/export.csv", "/admin/api/stats"):
        assert client.get(url).status_code == 302


def test_login_wrong_password(client):
    r = client.post("/admin/login", data={"username": "boss", "password": "wrong"})
    assert r.status_code == 200 and b"Wrong username" in r.data


def test_login_and_dashboard(admin):
    assert admin.get("/admin/").status_code == 200


def test_logout(admin):
    admin.post("/admin/logout")
    assert admin.get("/admin/").status_code == 302


# ---- admin actions ----
def seed(n=1, **kw):
    for i in range(n):
        db.session.add(Message(sender_name=f"User {i}", sender_email=f"u{i}@x.co", subject=f"Subj {i}",
                               message_content="body text here", category=kw.get("category", "Other"),
                               telegram_status="failed"))
    db.session.commit()


def test_detail_marks_read_and_status_change(admin, app):
    seed()
    admin.get("/admin/messages/1")
    assert db.session.get(Message, 1).status == "read"
    admin.post("/admin/messages/1/status", data={"status": "resolved"})
    assert db.session.get(Message, 1).status == "resolved"
    assert admin.post("/admin/messages/1/status", data={"status": "bogus"}).status_code == 400


def test_search_filter_and_pagination(admin, app):
    seed(12)
    seed(1, category="Complaints")
    assert b"Page 1 of 2" in admin.get("/admin/messages").data
    r = admin.get("/admin/messages?category=Complaints")
    assert b"13 messages" not in r.data and b"1 messages" in r.data
    assert b"User 3" in admin.get("/admin/messages?q=Subj 3").data


@patch("app.services.telegram.requests.post", return_value=tg_ok())
def test_retry_failed_notification(post, admin, app):
    seed()
    admin.post("/admin/messages/1/retry")
    assert db.session.get(Message, 1).telegram_status == "sent"


def test_delete(admin, app):
    seed()
    admin.post("/admin/messages/1/delete")
    assert Message.query.count() == 0


def test_csv_export_blocks_formula_injection(admin, app):
    db.session.add(Message(sender_name="=cmd()", sender_email="a@b.co", subject="s",
                           message_content="m", category="Other"))
    db.session.commit()
    body = admin.get("/admin/export.csv").data.decode()
    assert "'=cmd()" in body and body.startswith("id,date_utc")


def test_stats_api(admin, app):
    seed(3)
    d = admin.get("/admin/api/stats").json
    assert d["total"] == 3 and d["unread"] == 3 and d["telegram"]["failed"] == 3


# ---- errors / pages ----
def test_404_page_and_api_404(client):
    assert client.get("/nope").status_code == 404 and b"Page not found" in client.get("/nope").data
    assert client.get("/api/nope").json["ok"] is False


def test_landing_page_renders(client):
    r = client.get("/")
    assert r.status_code == 200 and b"contact-form" in r.data


def test_csrf_enforced_when_enabled(app):
    app.config["WTF_CSRF_ENABLED"] = True
    r = app.test_client().post("/api/messages", json=GOOD)
    assert r.status_code == 400
