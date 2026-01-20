import click
from werkzeug.security import generate_password_hash

from .extensions import db
from .models import CashDesk, User, UserRole


def register_commands(app):
    @app.cli.command("create-admin")
    @click.argument("username")
    @click.argument("password")
    def create_admin(username, password):
        if User.query.filter_by(username=username).first():
            click.echo("User already exists")
            return
        user = User(username=username, password_hash=generate_password_hash(password), role=UserRole.ADMIN)
        db.session.add(user)
        db.session.commit()
        click.echo("Admin created")

    @app.cli.command("seed-cash-desks")
    def seed_cash_desks():
        existing = {desk.name for desk in CashDesk.query.all()}
        for name in ["Caja 1", "Caja 2"]:
            if name not in existing:
                db.session.add(CashDesk(name=name))
        db.session.commit()
        click.echo("Cash desks seeded")
