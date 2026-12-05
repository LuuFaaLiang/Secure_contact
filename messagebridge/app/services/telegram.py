"""Telegram Bot API integration. The token is read server-side only and never logged."""
import html
import logging

import requests
from flask import current_app

log = logging.getLogger(__name__)


def format_message(msg):
    e = html.escape
    return (
        "📩 <b>NEW CONTACT MESSAGE</b>\n\n"
        f"👤 Name: {e(msg.sender_name)}\n"
        f"📧 Email: {e(msg.sender_email)}\n"
        f"📌 Category: {e(msg.category)}\n"
        f"📝 Subject: {e(msg.subject)}\n\n"
        f"💬 Message:\n{e(msg.message_content[:3000])}\n\n"
        f"🕒 Submitted: {msg.created_at:%Y-%m-%d %H:%M} UTC"
    )


def send_text(text):
    """Return (ok, error). Never raises."""
    token = current_app.config.get("TELEGRAM_BOT_TOKEN")
    chat_id = current_app.config.get("TELEGRAM_CHAT_ID")
    if not token or not chat_id:
        return False, "Telegram is not configured"
    try:
        r = requests.post(
            f"https://api.telegram.org/bot{token}/sendMessage",
            json={"chat_id": chat_id, "text": text, "parse_mode": "HTML"},
            timeout=8,
        )
        data = r.json()
    except requests.RequestException as exc:
        # log the class only: the exception text can contain the URL with the token
        log.warning("Telegram request failed: %s", type(exc).__name__)
        return False, "Telegram unreachable"
    except ValueError:
        return False, "Invalid response from Telegram"
    if r.status_code == 200 and data.get("ok"):
        return True, None
    return False, str(data.get("description", f"HTTP {r.status_code}"))[:200]


def notify(msg):
    ok, err = send_text(format_message(msg))
    msg.telegram_status = "sent" if ok else "failed"
    msg.telegram_error = None if ok else err
    return ok
