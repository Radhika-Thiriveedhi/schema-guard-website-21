"""Landing overview and health routes for SchemaGuard."""
from __future__ import annotations

from flask import Blueprint, jsonify, render_template

from models.comparison_model import ComparisonModel
from models.project_model import ProjectModel
from models.schema_model import SchemaModel

main_bp = Blueprint("main", __name__)


@main_bp.route("/")
def index():
    """Render SchemaGuard engineering workspace overview."""
    projects = ProjectModel.list_all()
    schemas = SchemaModel.list_all()
    comparisons = ComparisonModel.list_all()

    total_tables = sum(int(s.get("table_count", 0)) for s in schemas)
    total_columns = sum(int(s.get("column_count", 0)) for s in schemas)
    high_risk_count = sum(1 for c in comparisons if c.get("risk_level") in ("HIGH", "CRITICAL"))

    return render_template(
        "index.html",
        projects=projects[:6],
        schemas=schemas[:6],
        recent_comparisons=comparisons[:5],
        stats={
            "projects": len(projects),
            "schemas": len(schemas),
            "comparisons": len(comparisons),
            "high_risk": high_risk_count,
            "tables": total_tables,
            "columns": total_columns,
        },
    )


@main_bp.route("/api/health")
def health_check():
    """Return service health metadata."""
    return jsonify({"status": "ok", "service": "SchemaGuard", "version": "1.0.0"})
