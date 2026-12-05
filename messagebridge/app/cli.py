import click

from .extensions import db
from .models import Admin


def register(app):
    @app.cli.command("init-db")
    def init_db():
        """Create all tables."""
        db.create_all()
        click.echo("Database ready.")

    @app.cli.command("create-admin")
    @click.option("--username", prompt=True)
    @click.option("--password", prompt=True, hide_input=True, confirmation_prompt=True)
    def create_admin(username, password):
        """Create or reset an administrator."""
        if len(password) < 8:
            raise click.ClickException("Password must be at least 8 characters.")
        db.create_all()
        admin = Admin.query.filter_by(username=username).first() or Admin(username=username)
        admin.set_password(password)
        db.session.add(admin)
        db.session.commit()
        click.echo(f"Admin '{username}' saved.")
