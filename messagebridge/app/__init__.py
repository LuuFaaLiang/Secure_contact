from flask import Flask, jsonify, render_template, request
from flask_wtf.csrf import CSRFError

from . import cli
from .config import Config
from .extensions import csrf, db, limiter, migrate


def create_app(config=Config):
    app = Flask(__name__)
    app.config.from_object(config)
    db.init_app(app)
    migrate.init_app(app, db)
    csrf.init_app(app)
    limiter.init_app(app)
    cli.register(app)

    from .routes import admin, auth, public
    for m in (public, auth, admin):
        app.register_blueprint(m.bp)

    def wants_json():
        return request.path.startswith("/api/")

    @app.errorhandler(404)
    def not_found(_):
        return (jsonify(ok=False, errors={"form": "Not found."}), 404) if wants_json() \
            else (render_template("404.html"), 404)

    @app.errorhandler(429)
    def too_many(_):
        msg = "Too many attempts. Please wait a minute and try again."
        return (jsonify(ok=False, errors={"form": msg}), 429) if wants_json() \
            else (msg, 429)

    @app.errorhandler(CSRFError)
    def bad_csrf(_):
        msg = "Your session expired. Refresh the page and try again."
        return (jsonify(ok=False, errors={"form": msg}), 400) if wants_json() else (msg, 400)

    @app.errorhandler(500)
    def server_error(_):
        db.session.rollback()
        return (jsonify(ok=False, errors={"form": "Something went wrong."}), 500) if wants_json() \
            else (render_template("500.html"), 500)

    return app
