from functools import wraps

from flask import Blueprint, flash, redirect, render_template, request, session, url_for

from ..extensions import limiter
from ..models import Admin

bp = Blueprint("auth", __name__)


def login_required(view):
    @wraps(view)
    def wrapped(*a, **kw):
        if not session.get("admin_id"):
            return redirect(url_for("auth.login"))
        return view(*a, **kw)
    return wrapped


@bp.route("/admin/login", methods=["GET", "POST"])
@limiter.limit("10/minute", methods=["POST"])
def login():
    if request.method == "POST":
        admin = Admin.query.filter_by(username=request.form.get("username", "").strip()).first()
        if admin and admin.check_password(request.form.get("password", "")):
            session.clear()
            session["admin_id"] = admin.id
            return redirect(url_for("admin.dashboard"))
        flash("Wrong username or password.", "error")
    return render_template("login.html")


@bp.post("/admin/logout")
def logout():
    session.clear()
    return redirect(url_for("public.index"))
