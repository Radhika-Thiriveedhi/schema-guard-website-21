"""Dashboard KPI and Chart.js analytics routes."""
from __future__ import annotations

from collections import Counter

from flask import Blueprint, jsonify, render_template

from models.comparison_model import ComparisonModel
from models.project_model import ProjectModel
from models.report_model import ReportModel
from models.schema_model import SchemaModel

dashboard_bp = Blueprint("dashboard", __name__)


@dashboard_bp.route("/dashboard")
def dashboard():
    """Render executive schema safety and comparison dashboard."""
    projects = ProjectModel.list_all()
    schemas = SchemaModel.list_all()
    comparisons = ComparisonModel.list_all()
    history = ReportModel.list_history(limit=10)

    total_tables = sum(int(s.get("table_count", 0)) for s in schemas)
    total_columns = sum(int(s.get("column_count", 0)) for s in schemas)
    high_risk_comparisons = [c for c in comparisons if c.get("risk_level") in ("HIGH", "CRITICAL")]

    return render_template(
        "dashboard.html",
        metrics={
            "total_projects": len(projects),
            "total_schemas": len(schemas),
            "total_comparisons": len(comparisons),
            "high_risk_changes": len(high_risk_comparisons),
            "tables_tracked": total_tables,
            "columns_tracked": total_columns,
        },
        recent_comparisons=comparisons[:8],
        high_risk_alerts=high_risk_comparisons[:5],
        recent_history=history,
    )


@dashboard_bp.route("/api/dashboard/charts")
def dashboard_charts():
    """Provide structured Chart.js datasets for dashboard visualizations."""
    comparisons = ComparisonModel.list_all()
    schemas = SchemaModel.list_all()

    risk_counts = Counter(c.get("risk_level", "LOW") for c in comparisons)
    dialect_counts = Counter(s.get("dialect", "postgres").upper() for s in schemas)

    change_totals = {
        "Added Tables": sum(int(c.get("added_tables_count", 0)) for c in comparisons),
        "Deleted Tables": sum(int(c.get("deleted_tables_count", 0)) for c in comparisons),
        "Added Columns": sum(int(c.get("added_columns_count", 0)) for c in comparisons),
        "Deleted Columns": sum(int(c.get("deleted_columns_count", 0)) for c in comparisons),
        "Modified Columns": sum(int(c.get("modified_columns_count", 0)) for c in comparisons),
        "Constraint Changes": sum(int(c.get("constraint_changes_count", 0)) for c in comparisons),
    }

    recent_scores = [
        {
            "label": c.get("comparison_title", f"Cmp #{c['id']}")[:28],
            "score": float(c.get("overall_risk_score", 0)),
            "level": c.get("risk_level", "LOW"),
        }
        for c in reversed(comparisons[:8])
    ]

    return jsonify(
        {
            "risk_distribution": {
                "labels": ["CRITICAL", "HIGH", "MEDIUM", "LOW"],
                "values": [
                    risk_counts.get("CRITICAL", 0),
                    risk_counts.get("HIGH", 0),
                    risk_counts.get("MEDIUM", 0),
                    risk_counts.get("LOW", 0),
                ],
            },
            "change_breakdown": {
                "labels": list(change_totals.keys()),
                "values": list(change_totals.values()),
            },
            "dialect_mix": {
                "labels": list(dialect_counts.keys()) or ["POSTGRES"],
                "values": list(dialect_counts.values()) or [0],
            },
            "recent_scores": recent_scores,
        }
    )
