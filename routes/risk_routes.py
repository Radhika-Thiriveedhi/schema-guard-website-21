"""Risk evaluation, breaking changes, data-loss, and compatibility routes."""
from __future__ import annotations

from flask import Blueprint, redirect, render_template, url_for

from models.comparison_model import ComparisonModel
from services.risk_service import RiskService

risk_bp = Blueprint("risk", __name__)


@risk_bp.route("/risk")
def risk_index():
    """Redirect to the latest comparison's risk assessment or show empty guidance."""
    comparisons = ComparisonModel.list_all()
    if comparisons:
        return redirect(url_for("risk.risk_analysis", comparison_id=comparisons[0]["id"]))
    return render_template(
        "risk/risk_analysis.html",
        comparison=None,
        risk=None,
        diff={},
        all_comparisons=[],
    )


@risk_bp.route("/risk/<int:comparison_id>")
def risk_analysis(comparison_id: int):
    """Display comprehensive risk score, severity classification, and safety checklist."""
    bundle = RiskService.get_risk_bundle(comparison_id)
    if not bundle:
        return render_template("errors/404.html"), 404
    return render_template(
        "risk/risk_analysis.html",
        **bundle,
        all_comparisons=RiskService.list_recent_risk_comparisons(),
    )


@risk_bp.route("/risk/<int:comparison_id>/breaking-changes")
def breaking_changes(comparison_id: int):
    """Display breaking changes breakdown."""
    bundle = RiskService.get_risk_bundle(comparison_id)
    if not bundle:
        return render_template("errors/404.html"), 404
    return render_template("risk/breaking_changes.html", **bundle)


@risk_bp.route("/risk/<int:comparison_id>/data-loss")
def data_loss_risks(comparison_id: int):
    """Display data-loss hazards breakdown."""
    bundle = RiskService.get_risk_bundle(comparison_id)
    if not bundle:
        return render_template("errors/404.html"), 404
    return render_template("risk/data_loss_risks.html", **bundle)


@risk_bp.route("/risk/<int:comparison_id>/compatibility")
def compatibility_results(comparison_id: int):
    """Display backward compatibility and dialect caveat analysis."""
    bundle = RiskService.get_risk_bundle(comparison_id)
    if not bundle:
        return render_template("errors/404.html"), 404
    return render_template("risk/compatibility_results.html", **bundle)
