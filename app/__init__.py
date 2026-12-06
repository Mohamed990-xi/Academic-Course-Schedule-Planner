from flask import Flask
from pathlib import Path

from config import Config
from app.db import init_app, get_db


def create_app(test_config=None):

    app = Flask(__name__)

    app.config.from_object(Config)

    if test_config is not None:
        app.config.update(test_config)

    Path(app.config["DATABASE"]).parent.mkdir(
        parents=True,
        exist_ok=True
    )

    init_app(app)

    @app.get("/")
    def index():
        return "Academic Course & Schedule Planner"

    @app.get("/db-test")
    def database_test():
        db = get_db()
        db.execute("SELECT 1")

        return "Database connection successful"

    return app