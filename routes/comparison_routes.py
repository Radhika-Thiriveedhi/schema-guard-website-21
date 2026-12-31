"""Schema comparison, drilldown diffs, and What-If simulation routes."""
from __future__ import annotations

from flask import Blueprint, flash, jsonify, redirect, render_template, request, url_for

from models.project_model import ProjectModel
from models.schema_model import SchemaModel
from services.comparison_service import ComparisonService
from utils.constants import DIALECT_LABELS, SUPPORTED_DIALECTS

comparison_bp = Blueprint("comparisons", __name__)
comparison_service = ComparisonService()


@comparison_bp.route("/compare", methods=["GET", "POST"])
def compare_schemas():
    """Compare two stored schemas or run What-If simulation."""
    projects = ProjectModel.list_all()
    schemas = SchemaModel.list_all()

    if request.method == "POST":
        base_id = request.form.get("base_schema_id", type=int)
        target_id = request.form.get("target_schema_id", type=int)
        title = request.form.get("comparison_title", "")
        dialect = request.form.get("dialect") or None
        try:
            if not base_id or not target_id:
                raise ValueError("Please select both a base schema version and a target schema version.")
            comparison_id = comparison_service.compare_saved_schemas(
                base_schema_id=base_id,
                target_schema_id=target_id,
                comparison_title=title,
                dialect=dialect,
            )
            flash("Schema comparison completed and risk findings generated.", "success")
            return redirect(url_for("comparisons.comparison_results", comparison_id=comparison_id))
        except ValueError as exc:
            flash(str(exc), "danger")

    return render_template(
        "comparison/compare_schemas.html",
        projects=projects,
        schemas=schemas,
        dialects=SUPPORTED_DIALECTS,
        dialect_labels=DIALECT_LABELS,
        preselect_base=request.args.get("base_id", type=int),
        preselect_target=request.args.get("target_id", type=int),
    )


@comparison_bp.route("/api/what-if/analyze", methods=["POST"])
def what_if_analyze():
    """Run non-persisted What-If migration analysis on proposed SQL/JSON/CSV text."""
    payload = request.get_json(silent=True) or {}
    base_schema_id = payload.get("base_schema_id")
    proposed_content = payload.get("proposed_content", "")
    proposed_format = payload.get("proposed_format", "sql")
    dialect = payload.get("dialect", "postgres")

    try:
        if not base_schema_id:
            raise ValueError("Please select a base schema snapshot.")
        result = comparison_service.simulate_what_if(
            base_schema_id=int(base_schema_id),
            proposed_content=proposed_content,
            proposed_format=proposed_format,
            dialect=dialect,
        )
        return jsonify(
            {
                "ok": True,
                "risk_score": result["risk"]["risk_score"],
                "risk_level": result["risk"]["risk_level"],
                "summary": result["risk"]["summary"],
                "counts": result["diff"]["counts"],
                "breaking_changes": result["risk"]["breaking_changes"],
                "data_loss_risks": result["risk"]["data_loss_risks"],
                "recommendations": result["risk"]["recommendations"],
                "forward_sql": result["preview"]["forward_sql"],
                "rollback_sql": result["preview"]["rollback_sql"],
            }
        )
    except Exception as exc:
        return jsonify({"ok": False, "error": str(exc)}), 400


def _load_bundle_or_404(comparison_id: int):
    bundle = comparison_service.get_comparison_bundle(comparison_id)
    if not bundle:
        return None
    return bundle


@comparison_bp.route("/comparisons/<int:comparison_id>")
def comparison_results(comparison_id: int):
    """Render master comparison diff results and summary metrics."""
    bundle = _load_bundle_or_404(comparison_id)
    if not bundle:
        return render_template("errors/404.html"), 404
    return render_template("comparison/comparison_results.html", **bundle, dialect_labels=DIALECT_LABELS)


@comparison_bp.route("/comparisons/<int:comparison_id>/added-tables")
def added_tables(comparison_id: int):
    """Render newly added tables drilldown."""
    bundle = _load_bundle_or_404(comparison_id)
    if not bundle:
        return render_template("errors/404.html"), 404
    return render_template("comparison/added_tables.html", **bundle)


@comparison_bp.route("/comparisons/<int:comparison_id>/deleted-tables")
def deleted_tables(comparison_id: int):
    """Render deleted tables drilldown."""
    bundle = _load_bundle_or_404(comparison_id)
    if not bundle:
        return render_template("errors/404.html"), 404
    return render_template("comparison/deleted_tables.html", **bundle)


@comparison_bp.route("/comparisons/<int:comparison_id>/added-columns")
def added_columns(comparison_id: int):
    """Render added columns drilldown."""
    bundle = _load_bundle_or_404(comparison_id)
    if not bundle:
        return render_template("errors/404.html"), 404
    return render_template("comparison/added_columns.html", **bundle)


@comparison_bp.route("/comparisons/<int:comparison_id>/deleted-columns")
def deleted_columns(comparison_id: int):
    """Render deleted columns drilldown."""
    bundle = _load_bundle_or_404(comparison_id)
    if not bundle:
        return render_template("errors/404.html"), 404
    return render_template("comparison/deleted_columns.html", **bundle)


@comparison_bp.route("/comparisons/<int:comparison_id>/modified-columns")
def modified_columns(comparison_id: int):
    """Render modified columns drilldown."""
    bundle = _load_bundle_or_404(comparison_id)
    if not bundle:
        return render_template("errors/404.html"), 404
    return render_template("comparison/modified_columns.html", **bundle)


@comparison_bp.route("/comparisons/<int:comparison_id>/constraint-changes")
def constraint_changes(comparison_id: int):
    """Render constraint and index changes drilldown."""
    bundle = _load_bundle_or_404(comparison_id)
    if not bundle:
        return render_template("errors/404.html"), 404
    return render_template("comparison/constraint_changes.html", **bundle)
