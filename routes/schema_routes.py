"""Schema inspection, structure catalog, and export routes."""
from __future__ import annotations

from flask import Blueprint, Response, flash, redirect, render_template, request, url_for

from models.project_model import ProjectModel
from models.table_model import TableModel
from services.schema_service import SchemaService
from utils.constants import DIALECT_LABELS

schema_bp = Blueprint("schemas", __name__)
schema_service = SchemaService()


@schema_bp.route("/schemas")
def list_schemas():
    """List all uploaded schema versions with optional filtering."""
    project_id = request.args.get("project_id", type=int)
    fmt_filter = (request.args.get("format") or "").strip().lower()
    dialect_filter = (request.args.get("dialect") or "").strip().lower()

    schemas = schema_service.list_schemas(project_id=project_id)
    if fmt_filter:
        schemas = [s for s in schemas if s.get("source_format", "").lower() == fmt_filter]
    if dialect_filter:
        schemas = [s for s in schemas if s.get("dialect", "").lower() == dialect_filter]

    return render_template(
        "schemas/schemas.html",
        schemas=schemas,
        projects=ProjectModel.list_all(),
        selected_project_id=project_id,
        fmt_filter=fmt_filter,
        dialect_filter=dialect_filter,
        dialect_labels=DIALECT_LABELS,
    )


@schema_bp.route("/schemas/<int:schema_id>")
def schema_details(schema_id: int):
    """Display full normalized schema overview, tables, hygiene findings, and raw source."""
    schema = schema_service.get_schema_details(schema_id)
    if not schema:
        return render_template("errors/404.html"), 404

    tables = TableModel.list_by_schema(schema_id)
    project_schemas = schema_service.list_schemas(project_id=schema["project_id"])
    return render_template(
        "schemas/schema_details.html",
        schema=schema,
        tables=tables,
        project_schemas=project_schemas,
        dialect_labels=DIALECT_LABELS,
    )


@schema_bp.route("/schemas/<int:schema_id>/structure")
def schema_structure(schema_id: int):
    """Render searchable Pandas-derived column & constraint structure matrix."""
    schema = schema_service.get_schema_details(schema_id)
    if not schema:
        return render_template("errors/404.html"), 404

    search = (request.args.get("q") or "").strip().lower()
    df = schema_service.build_structure_dataframe(schema_id)
    rows = df.to_dict(orient="records") if not df.empty else []
    if search:
        rows = [
            r for r in rows
            if search in r["table_name"].lower()
            or search in r["column_name"].lower()
            or search in r["raw_type"].lower()
        ]
    tables = TableModel.list_by_schema(schema_id)
    table_id_map = {t["table_name"]: t["id"] for t in tables}

    return render_template(
        "schemas/schema_structure.html",
        schema=schema,
        rows=rows,
        table_id_map=table_id_map,
        search_query=request.args.get("q", ""),
    )


@schema_bp.route("/schemas/<int:schema_id>/export/<fmt>")
def export_schema(schema_id: int, fmt: str):
    """Export normalized schema as JSON or CSV."""
    schema = schema_service.get_schema_details(schema_id)
    if not schema:
        return render_template("errors/404.html"), 404

    slug = f"{schema['project_slug']}_{schema['version_label']}"
    if fmt == "json":
        return Response(
            schema_service.export_normalized_json(schema_id),
            mimetype="application/json",
            headers={"Content-Disposition": f"attachment; filename={slug}.json"},
        )
    if fmt == "csv":
        return Response(
            schema_service.export_schema_csv(schema_id),
            mimetype="text/csv",
            headers={"Content-Disposition": f"attachment; filename={slug}.csv"},
        )
    return Response(
        schema.get("raw_content", ""),
        mimetype="text/plain",
        headers={"Content-Disposition": f"attachment; filename={slug}.sql"},
    )


@schema_bp.route("/schemas/<int:schema_id>/delete", methods=["POST"])
def delete_schema(schema_id: int):
    """Delete a schema version."""
    schema = schema_service.get_schema_details(schema_id)
    if not schema:
        flash("Schema not found.", "warning")
        return redirect(url_for("schemas.list_schemas"))
    project_id = schema["project_id"]
    schema_service.delete_schema(schema_id)
    flash(f"Deleted schema version '{schema['version_label']}'.", "info")
    return redirect(url_for("projects.project_details", project_id=project_id))
