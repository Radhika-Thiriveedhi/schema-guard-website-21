"""SchemaGuard Flask application entry point and factory."""
from __future__ import annotations

from pathlib import Path
from typing import Any

from flask import Flask, render_template

from config import Config
from database.db import close_db, init_db
from routes import ALL_BLUEPRINTS
from services.project_service import seed_demo_workspace_if_empty
from utils.date_utils import format_display_date


def create_app(test_config: dict[str, Any] | None = None) -> Flask:
    """Create, configure, and initialize the SchemaGuard Flask application."""
    app = Flask(__name__, instance_relative_config=True)
    app.config.from_object(Config)
    if test_config:
        app.config.update(test_config)

    # Ensure required runtime directories exist
    for folder_key in (
        "INSTANCE_DIR",
        "UPLOAD_FOLDER",
        "GENERATED_MIGRATIONS_FOLDER",
        "GENERATED_REPORTS_FOLDER",
    ):
        Path(app.config[folder_key]).mkdir(parents=True, exist_ok=True)

    db_path = Path(app.config["DATABASE_PATH"])
    init_db(db_path)

    app.teardown_appcontext(close_db)

    for bp in ALL_BLUEPRINTS:
        app.register_blueprint(bp)

    app.jinja_env.filters["fmt_date"] = format_display_date

    @app.errorhandler(404)
    def page_not_found(_error):
        return render_template("errors/404.html"), 404

    @app.errorhandler(500)
    def internal_server_error(_error):
        return render_template("errors/500.html"), 500

    if app.config.get("AUTO_SEED_DEMO", True):
        with app.app_context():
            seed_demo_workspace_if_empty()

    return app


app = create_app()

if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000, debug=Config.DEBUG)
