"""Project management routes."""
from __future__ import annotations

from flask import Blueprint, flash, jsonify, redirect, render_template, request, url_for

from models.comparison_model import ComparisonModel
from models.schema_model import SchemaModel
from services.project_service import ProjectService
from utils.constants import DIALECT_LABELS, SUPPORTED_DIALECTS

project_bp = Blueprint("projects", __name__)


@project_bp.route("/projects")
def list_projects():
    """List all database projects with filter support."""
    q = (request.args.get("q") or "").strip().lower()
    dialect_filter = (request.args.get("dialect") or "").strip().lower()
    projects = ProjectService.list_projects()

    if q:
        projects = [
            p for p in projects
            if q in p["name"].lower() or q in (p.get("description") or "").lower() or q in (p.get("owner_team") or "").lower()
        ]
    if dialect_filter:
        projects = [p for p in projects if p.get("default_dialect", "").lower() == dialect_filter]

    return render_template(
        "projects/projects.html",
        projects=projects,
        search_query=request.args.get("q", ""),
        dialect_filter=dialect_filter,
        dialects=SUPPORTED_DIALECTS,
        dialect_labels=DIALECT_LABELS,
    )


@project_bp.route("/projects/create", methods=["GET", "POST"])
def create_project():
    """Create a new database schema monitoring project."""
    if request.method == "POST":
        name = request.form.get("name", "")
        description = request.form.get("description", "")
        default_dialect = request.form.get("default_dialect", "postgres")
        environment = request.form.get("environment", "production")
        owner_team = request.form.get("owner_team", "Platform Data Engineering")
        try:
            project_id = ProjectService.create_project(
                name=name,
                description=description,
                default_dialect=default_dialect,
                environment=environment,
                owner_team=owner_team,
            )
            flash(f"Project '{name.strip()}' created successfully.", "success")
            return redirect(url_for("projects.project_details", project_id=project_id))
        except ValueError as exc:
            flash(str(exc), "danger")

    return render_template(
        "projects/create_project.html",
        dialects=SUPPORTED_DIALECTS,
        dialect_labels=DIALECT_LABELS,
    )


@project_bp.route("/projects/<int:project_id>")
def project_details(project_id: int):
    """Display project versions, evolution timeline, and quick compare controls."""
    project = ProjectService.get_project(project_id)
    if not project:
        return render_template("errors/404.html"), 404

    schemas = SchemaModel.list_all(project_id=project_id)
    evolution = ProjectService.get_version_evolution(project_id)
    comparisons = ComparisonModel.list_all(project_id=project_id)

    return render_template(
        "projects/project_details.html",
        project=project,
        schemas=schemas,
        evolution=evolution,
        comparisons=comparisons,
        dialect_labels=DIALECT_LABELS,
    )


@project_bp.route("/projects/<int:project_id>/delete", methods=["POST"])
def delete_project(project_id: int):
    """Delete a project."""
    project = ProjectService.get_project(project_id)
    if not project:
        flash("Project not found.", "warning")
        return redirect(url_for("projects.list_projects"))
    ProjectService.delete_project(project_id)
    flash(f"Deleted project '{project['name']}'.", "info")
    return redirect(url_for("projects.list_projects"))


@project_bp.route("/api/projects/<int:project_id>/schemas")
def api_project_schemas(project_id: int):
    """Return schemas belonging to a project for dynamic UI selection."""
    schemas = SchemaModel.list_all(project_id=project_id)
    return jsonify(
        [
            {
                "id": s["id"],
                "version_label": s["version_label"],
                "dialect": s["dialect"],
                "source_format": s["source_format"],
                "table_count": s["table_count"],
                "column_count": s["column_count"],
            }
            for s in schemas
        ]
    )
