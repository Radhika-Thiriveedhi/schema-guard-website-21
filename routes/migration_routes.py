"""Migration script preview, generation, validation, and rollback routes."""
from __future__ import annotations

from pathlib import Path

from flask import Blueprint, Response, current_app, flash, redirect, render_template, request, url_for

from config import Config
from models.comparison_model import ComparisonModel
from services.migration_service import MigrationService
from utils.constants import DIALECT_LABELS, SUPPORTED_DIALECTS

migration_bp = Blueprint("migration", __name__)
migration_service = MigrationService()


@migration_bp.route("/migration")
def migration_index():
    """Route to the latest comparison's migration workbench or empty state."""
    comparisons = ComparisonModel.list_all()
    if comparisons:
        return redirect(url_for("migration.migration_analysis", comparison_id=comparisons[0]["id"]))
    return render_template("migration/migration_analysis.html", comparison=None, preview=None, saved_script=None, risk={}, all_comparisons=[])


@migration_bp.route("/migration/<int:comparison_id>", methods=["GET", "POST"])
def migration_analysis(comparison_id: int):
    """Display migration execution order, safety overview, and dialect generator."""
    dialect = request.values.get("dialect") or None
    if request.method == "POST":
        try:
            migration_service.generate_and_save(
                comparison_id=comparison_id,
                dialect=dialect,
                output_dir=Path(current_app.config.get("GENERATED_MIGRATIONS_FOLDER", Config.GENERATED_MIGRATIONS_FOLDER)),
            )
            flash("Proposed SQL migration and rollback scripts generated for review.", "success")
            return redirect(url_for("migration.generated_migration", comparison_id=comparison_id, dialect=dialect))
        except ValueError as exc:
            flash(str(exc), "danger")

    try:
        ctx = migration_service.get_latest_or_preview(comparison_id, dialect=dialect)
    except ValueError:
        return render_template("errors/404.html"), 404

    return render_template(
        "migration/migration_analysis.html",
        **ctx,
        all_comparisons=ComparisonModel.list_all(),
        dialects=SUPPORTED_DIALECTS,
        dialect_labels=DIALECT_LABELS,
    )


@migration_bp.route("/migration/<int:comparison_id>/preview")
def migration_preview(comparison_id: int):
    """Side-by-side forward and rollback SQL preview."""
    dialect = request.args.get("dialect") or None
    try:
        ctx = migration_service.get_latest_or_preview(comparison_id, dialect=dialect)
    except ValueError:
        return render_template("errors/404.html"), 404
    return render_template(
        "migration/migration_preview.html",
        **ctx,
        dialects=SUPPORTED_DIALECTS,
        dialect_labels=DIALECT_LABELS,
    )


@migration_bp.route("/migration/<int:comparison_id>/generated", methods=["GET", "POST"])
def generated_migration(comparison_id: int):
    """Display saved/generated proposed forward migration SQL and syntax validation status."""
    dialect = request.values.get("dialect") or None
    if request.method == "POST":
        migration_service.generate_and_save(
            comparison_id=comparison_id,
            dialect=dialect,
            output_dir=Path(current_app.config.get("GENERATED_MIGRATIONS_FOLDER", Config.GENERATED_MIGRATIONS_FOLDER)),
        )
        flash("Migration SQL snapshot saved.", "success")

    try:
        ctx = migration_service.get_latest_or_preview(comparison_id, dialect=dialect)
    except ValueError:
        return render_template("errors/404.html"), 404
    return render_template(
        "migration/generated_migration.html",
        **ctx,
        dialects=SUPPORTED_DIALECTS,
        dialect_labels=DIALECT_LABELS,
    )


@migration_bp.route("/migration/<int:comparison_id>/rollback")
def rollback_preview(comparison_id: int):
    """Display rollback feasibility matrix and generated rollback SQL."""
    dialect = request.args.get("dialect") or None
    try:
        ctx = migration_service.get_latest_or_preview(comparison_id, dialect=dialect)
    except ValueError:
        return render_template("errors/404.html"), 404
    return render_template("migration/rollback_preview.html", **ctx)


@migration_bp.route("/migration/<int:comparison_id>/download/<kind>")
def download_migration(comparison_id: int, kind: str):
    """Download forward SQL, rollback SQL, or Markdown runbook."""
    dialect = request.args.get("dialect") or None
    try:
        ctx = migration_service.get_latest_or_preview(comparison_id, dialect=dialect)
    except ValueError:
        return render_template("errors/404.html"), 404

    eff_dialect = ctx["preview"]["dialect"]
    if kind == "rollback":
        return Response(
            ctx["preview"]["rollback_sql"],
            mimetype="text/sql",
            headers={"Content-Disposition": f"attachment; filename=rollback_{comparison_id}_{eff_dialect}.sql"},
        )
    if kind == "runbook":
        return Response(
            ctx["runbook_markdown"],
            mimetype="text/markdown",
            headers={"Content-Disposition": f"attachment; filename=migration_runbook_{comparison_id}.md"},
        )
    return Response(
        ctx["preview"]["forward_sql"],
        mimetype="text/sql",
        headers={"Content-Disposition": f"attachment; filename=migration_{comparison_id}_{eff_dialect}.sql"},
    )
