from flask import (Blueprint, Response, abort, flash, jsonify, redirect, render_template,
                   request, url_for)

from ..extensions import db
from ..models import Message
from ..services import messages as svc
from ..services import telegram
from .auth import login_required

bp = Blueprint("admin", __name__, url_prefix="/admin")


@bp.before_request
@login_required
def _guard():
    pass


@bp.context_processor
def _badge():
    return {"unread_count": Message.query.filter_by(status="unread").count()}


@bp.get("/")
def dashboard():
    recent = Message.query.order_by(Message.created_at.desc()).limit(6).all()
    return render_template("dashboard.html", s=svc.stats(), recent=recent)


@bp.get("/api/stats")
def api_stats():
    return jsonify(svc.stats())


@bp.get("/messages")
def messages():
    page = request.args.get("page", 1, type=int)
    pg = svc.apply_filters(Message.query, request.args).paginate(page=page, per_page=10, error_out=False)
    args = {k: v for k, v in request.args.items() if k != "page" and v}
    return render_template("messages.html", pg=pg, args=args, categories=svc.CATEGORIES,
                           statuses=Message.STATUSES, tg=Message.TG_STATUSES)


@bp.get("/messages/<int:mid>")
def detail(mid):
    msg = db.get_or_404(Message, mid)
    if msg.status == "unread":
        msg.status = "read"
        db.session.commit()
    return render_template("message.html", m=msg)


@bp.post("/messages/<int:mid>/status")
def set_status(mid):
    msg = db.get_or_404(Message, mid)
    status = request.form.get("status")
    if status not in Message.STATUSES:
        abort(400)
    msg.status = status
    db.session.commit()
    flash(f"Marked as {status}.", "success")
    return redirect(request.referrer or url_for("admin.detail", mid=mid))


@bp.post("/messages/<int:mid>/delete")
def delete(mid):
    db.session.delete(db.get_or_404(Message, mid))
    db.session.commit()
    flash("Message deleted.", "success")
    return redirect(url_for("admin.messages"))


@bp.post("/messages/<int:mid>/retry")
def retry(mid):
    msg = db.get_or_404(Message, mid)
    ok = telegram.notify(msg)
    db.session.commit()
    flash("Telegram notification sent." if ok else f"Telegram failed: {msg.telegram_error}",
          "success" if ok else "error")
    return redirect(request.referrer or url_for("admin.detail", mid=mid))


@bp.get("/export.csv")
def export():
    rows = svc.apply_filters(Message.query, request.args).all()
    return Response(svc.to_csv(rows), mimetype="text/csv",
                    headers={"Content-Disposition": "attachment; filename=messages.csv"})
