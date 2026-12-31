"""Safer migration & schema recommendations routes."""
from __future__ import annotations

from flask import Blueprint, redirect, render_template, url_for

from models.comparison_model import ComparisonModel
from services.risk_service import RiskService

recommendation_bp = Blueprint("recommendations", __name__)


@recommendation_bp.route("/recommendations")
def recommendations_index():
    """Redirect to latest comparison recommendations or show empty state."""
    comparisons = ComparisonModel.list_all()
    if comparisons:
        return redirect(url_for("recommendations.recommendations_view", comparison_id=comparisons[0]["id"]))
    return render_template(
        "recommendations/recommendations.html",
        comparison=None,
        risk=None,
        all_comparisons=[],
    )


@recommendation_bp.route("/recommendations/<int:comparison_id>")
def recommendations_view(comparison_id: int):
    """Display prioritized engineering recommendations for safer rollout."""
    bundle = RiskService.get_risk_bundle(comparison_id)
    if not bundle:
        return render_template("errors/404.html"), 404
    return render_template(
        "recommendations/recommendations.html",
        **bundle,
        all_comparisons=ComparisonModel.list_all(),
    )
