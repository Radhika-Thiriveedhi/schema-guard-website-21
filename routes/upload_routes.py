"""Schema upload routes supporting .sql, .json, .csv, SQLite .db inspection, and pasted text."""
from __future__ import annotations

from pathlib import Path

from flask import Blueprint, current_app, flash, redirect, render_template, request, url_for

from config import Config
from models.project_model import ProjectModel
from services.upload_service import UploadService
from utils.constants import DIALECT_LABELS, SUPPORTED_DIALECTS

upload_bp = Blueprint("upload", __name__)
upload_service = UploadService()


@upload_bp.route("/upload", methods=["GET", "POST"])
def upload_schema():
    """Render schema upload workspace and register submitted schema versions."""
    projects = ProjectModel.list_all()
    selected_project_id = request.args.get("project_id", type=int)

    if request.method == "POST":
        project_id = request.form.get("project_id", type=int)
        version_label = request.form.get("version_label", "").strip()
        dialect = request.form.get("dialect", "postgres")
        source_format = request.form.get("source_format", "sql")
        notes = request.form.get("notes", "")
        raw_text = request.form.get("raw_content", "")
        uploaded_file = request.files.get("schema_file")

        try:
            if not project_id:
                raise ValueError("Please select a target project before uploading a schema.")

            if uploaded_file and uploaded_file.filename:
                schema_id = upload_service.register_schema_from_upload(
                    project_id=project_id,
                    version_label=version_label,
                    file_storage=uploaded_file,
                    dialect=dialect,
                    notes=notes,
                    upload_dir=Path(current_app.config.get("UPLOAD_FOLDER", Config.UPLOAD_FOLDER)),
                )
            else:
                schema_id = upload_service.register_schema_from_text(
                    project_id=project_id,
                    version_label=version_label,
                    raw_content=raw_text,
                    source_format=source_format,
                    dialect=dialect,
                    notes=notes,
                )
            flash(f"Schema version '{version_label}' parsed and registered.", "success")
            return redirect(url_for("schemas.schema_details", schema_id=schema_id))
        except ValueError as exc:
            flash(str(exc), "danger")

    return render_template(
        "schemas/upload_schema.html",
        projects=projects,
        selected_project_id=selected_project_id,
        dialects=SUPPORTED_DIALECTS,
        dialect_labels=DIALECT_LABELS,
    )
