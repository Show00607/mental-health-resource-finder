from flask import Flask

from app.config import Config
from app.extensions import db, swagger


def create_app(config_object=Config):
    app = Flask(__name__)
    app.config.from_object(config_object)

    if not app.config.get("SQLALCHEMY_DATABASE_URI"):
        raise RuntimeError("DATABASE_URL is required. Copy .env.example to .env and configure it.")

    db.init_app(app)

    from app.controllers.api_controller import api

    app.register_blueprint(api, url_prefix="/api")
    from app.controllers.page_controller import pages

    app.register_blueprint(pages)
    swagger.init_app(app)
    app.add_url_rule("/swagger", "swagger_ui", app.view_functions["flasgger.apidocs"])

    from app.commands import register_commands

    register_commands(app)

    @app.cli.command("create-tables")
    def create_tables():
        """Create all ORM-managed database tables."""
        db.create_all()
        print("Database tables created.")

    return app
