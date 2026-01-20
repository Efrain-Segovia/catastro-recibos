from flask import Flask, jsonify, request

from .config import DevelopmentConfig
from .extensions import db, login_manager, migrate
from .models import User


def create_app(config_object=DevelopmentConfig):
    app = Flask(__name__)
    app.config.from_object(config_object)

    db.init_app(app)
    login_manager.init_app(app)
    migrate.init_app(app, db)

    from .auth.routes import auth_bp
    from .receipts.routes import receipts_bp
    from .reports.routes import reports_bp
    from .views import views_bp

    app.register_blueprint(auth_bp)
    app.register_blueprint(receipts_bp)
    app.register_blueprint(reports_bp)
    app.register_blueprint(views_bp)

    @login_manager.user_loader
    def load_user(user_id):
        return User.query.get(int(user_id))

    login_manager.login_view = "auth.login"
    @login_manager.unauthorized_handler
    def unauthorized():
        if request.path.startswith("/api/"):
            return jsonify({"error": "authentication required"}), 401
        return login_manager.unauthorized()

    from .commands import register_commands

    register_commands(app)

    return app
