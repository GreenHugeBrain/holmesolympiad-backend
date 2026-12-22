import logging
import os

import click
from flask import Flask, jsonify
from sqlalchemy import text
from werkzeug.middleware.proxy_fix import ProxyFix

from .config import CONFIG
from .errors import register_error_handlers
from .extensions import cors, db, jwt, limiter, migrate


def create_app(config_name=None):
    cfg = CONFIG[config_name or os.getenv("APP_ENV", "development")]
    app = Flask(__name__)
    app.config.from_object(cfg)
    if hasattr(cfg, "init_app"):
        cfg.init_app(app)
    if app.config["BEHIND_PROXY"]:
        app.wsgi_app = ProxyFix(app.wsgi_app, x_for=1, x_proto=1, x_host=1)
    if not app.testing:
        logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")

    db.init_app(app)
    migrate.init_app(app, db)
    jwt.init_app(app)
    limiter.init_app(app)
    cors.init_app(app, resources={r"/api/*": {"origins": app.config["CORS_ORIGINS"]}})
    register_error_handlers(app)

    from . import models  # noqa: F401  (register models for migrations)
    from .resources import bp
    app.register_blueprint(bp)

    @app.get("/health")
    @limiter.exempt
    def health():
        db.session.execute(text("SELECT 1"))
        return jsonify(status="ok")

    @app.after_request
    def security_headers(resp):
        resp.headers.setdefault("X-Content-Type-Options", "nosniff")
        resp.headers.setdefault("Referrer-Policy", "no-referrer")
        if resp.mimetype == "application/json":
            resp.headers.setdefault("Cache-Control", "no-store")
        return resp

    @app.cli.command("create-admin")
    @click.option("--email", prompt=True)
    @click.password_option()
    def create_admin(email, password):
        """Create (or promote) an administrator account."""
        from .models import Role, User
        user = User.query.filter_by(email=email.lower()).first() or User(email=email.lower())
        user.role = Role.ADMIN
        user.set_password(password)
        db.session.add(user)
        db.session.commit()
        click.echo(f"Admin ready: {user.email}")

    return app
