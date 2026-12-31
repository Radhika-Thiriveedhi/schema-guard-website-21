"""Routes package exporting Flask blueprints."""
from routes.comparison_routes import comparison_bp
from routes.dashboard_routes import dashboard_bp
from routes.history_routes import history_bp
from routes.main_routes import main_bp
from routes.migration_routes import migration_bp
from routes.project_routes import project_bp
from routes.recommendation_routes import recommendation_bp
from routes.relationship_routes import relationship_bp
from routes.report_routes import report_bp
from routes.risk_routes import risk_bp
from routes.schema_routes import schema_bp
from routes.table_routes import table_bp
from routes.upload_routes import upload_bp

ALL_BLUEPRINTS = [
    main_bp,
    dashboard_bp,
    project_bp,
    upload_bp,
    schema_bp,
    table_bp,
    comparison_bp,
    relationship_bp,
    risk_bp,
    migration_bp,
    recommendation_bp,
    history_bp,
    report_bp,
]

__all__ = ["ALL_BLUEPRINTS"]
