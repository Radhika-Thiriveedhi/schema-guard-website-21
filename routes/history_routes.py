"""Comparison and schema evolution history routes."""
from __future__ import annotations

from flask import Blueprint, render_template, request

from models.comparison_model import ComparisonModel
from models.project_model import ProjectModel
from models.report_model import ReportModel

history_bp = Blueprint("history", __name__)


@history_bp.route("/history")
def comparison_history():
    """Render searchable comparison history and audit activity timeline."""
    project_id = request.args.get("project_id", type=int)
    risk_filter = (request.args.get("risk_level") or "").strip().upper()
    q = (request.args.get("q") or "").strip().lower()

    comparisons = ComparisonModel.list_all(project_id=project_id)
    if risk_filter:
        comparisons = [c for c in comparisons if c.get("risk_level") == risk_filter]
    if q:
        comparisons = [
            c for c in comparisons
            if q in c.get("comparison_title", "").lower() or q in c.get("project_name", "").lower()
        ]

    audit_events = ReportModel.list_history(limit=40)
    return render_template(
        "history/comparison_history.html",
        comparisons=comparisons,
        audit_events=audit_events,
        projects=ProjectModel.list_all(),
        selected_project_id=project_id,
        risk_filter=risk_filter,
        search_query=request.args.get("q", ""),
    )
