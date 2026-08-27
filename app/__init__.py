from flask import Flask
from flask_login import LoginManager
from flask_migrate import Migrate
from flask_sqlalchemy import SQLAlchemy

from config import config


db = SQLAlchemy()
migrate = Migrate()
login_manager = LoginManager()
login_manager.login_view = "auth.login"


@login_manager.user_loader
def load_user(user_id):
    from app.models import User

    return User.query.get(int(user_id))


def create_app(config_name: str = "default"):
    flask_app = Flask(__name__)
    flask_app.config.from_object(config[config_name])

    db.init_app(flask_app)
    migrate.init_app(flask_app, db)
    login_manager.init_app(flask_app)

    from app.routes.main import main_bp
    from app.routes.auth import auth_bp

    flask_app.register_blueprint(main_bp)
    flask_app.register_blueprint(auth_bp)

    with flask_app.app_context():
        import app.models
        db.create_all()

    return flask_app
