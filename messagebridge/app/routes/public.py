from flask import Blueprint, jsonify, render_template, request

from ..extensions import db, limiter
from ..services import messages as svc
from ..services import telegram

bp = Blueprint("public", __name__)


@bp.get("/")
def index():
    return render_template("index.html", categories=svc.CATEGORIES)


@bp.get("/health")
def health():
    return {"status": "ok"}


@bp.post("/api/messages")
@limiter.limit("5/minute;30/hour")
def submit():
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return jsonify(ok=False, errors={"form": "Invalid request."}), 400
    if data.get("website"):  # honeypot: real visitors never see this field
        return jsonify(ok=True, message="Message sent.")
    clean, errors = svc.validate(data)
    if errors:
        return jsonify(ok=False, errors=errors), 422
    msg, created = svc.create_message(clean)
    if created:
        telegram.notify(msg)  # failure is recorded, never raised: the message is already stored
        db.session.commit()
    return jsonify(
        ok=True,
        message="Message sent.",
        thank_you=f"Thanks {msg.sender_name.split()[0]}, we received “{msg.subject}” "
                  f"and will reply to {msg.sender_email}.",
    ), 201 if created else 200
