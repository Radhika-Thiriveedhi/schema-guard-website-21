"""Table inspection routes."""
from __future__ import annotations

from flask import Blueprint, render_template

from services.table_service import TableService

table_bp = Blueprint("tables", __name__)


@table_bp.route("/tables/<int:table_id>")
@table_bp.route("/schemas/<int:schema_id>/tables/<int:table_id>")
def table_details(table_id: int, schema_id: int | None = None):
    """Display columns, constraints, indexes, relationships, and version history for a table."""
    details = TableService.get_table_details(table_id)
    if not details:
        return render_template("errors/404.html"), 404
    return render_template("schemas/table_details.html", **details)
