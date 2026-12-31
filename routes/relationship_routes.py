"""Relationship analysis, Cytoscape graph, and dependency order routes."""
from __future__ import annotations

from flask import Blueprint, Response, jsonify, render_template, request

from models.comparison_model import ComparisonModel
from models.schema_model import SchemaModel
from services.relationship_service import RelationshipService

relationship_bp = Blueprint("relationships", __name__)
rel_service = RelationshipService()


@relationship_bp.route("/relationships")
def relationships_index():
    """Display foreign key relationships, orphaned links, and cascade analysis."""
    schemas = SchemaModel.list_all()
    schema_id = request.args.get("schema_id", type=int) or (schemas[0]["id"] if schemas else None)
    context = rel_service.get_schema_relationship_context(schema_id) if schema_id else None
    return render_template(
        "relationships/relationships.html",
        schemas=schemas,
        selected_schema_id=schema_id,
        context=context,
    )


@relationship_bp.route("/relationships/graph")
def relationship_graph():
    """Render interactive Cytoscape.js ER and migration impact graph."""
    schemas = SchemaModel.list_all()
    comparisons = ComparisonModel.list_all()

    comparison_id = request.args.get("comparison_id", type=int)
    schema_id = request.args.get("schema_id", type=int)
    if not comparison_id and not schema_id:
        if comparisons:
            comparison_id = comparisons[0]["id"]
        elif schemas:
            schema_id = schemas[0]["id"]

    return render_template(
        "relationships/relationship_graph.html",
        schemas=schemas,
        comparisons=comparisons,
        selected_schema_id=schema_id,
        selected_comparison_id=comparison_id,
    )


@relationship_bp.route("/relationships/dependencies")
@relationship_bp.route("/relationships/dependencies/<int:schema_id>")
def dependency_details(schema_id: int | None = None):
    """Display topological creation/drop ordering and per-table blast radius."""
    schemas = SchemaModel.list_all()
    target_id = schema_id or request.args.get("schema_id", type=int) or (schemas[0]["id"] if schemas else None)
    context = rel_service.get_schema_relationship_context(target_id) if target_id else None
    return render_template(
        "relationships/dependency_details.html",
        schemas=schemas,
        selected_schema_id=target_id,
        context=context,
    )


@relationship_bp.route("/api/graph/schema/<int:schema_id>")
def api_schema_graph(schema_id: int):
    """Return Cytoscape JSON elements for a schema snapshot."""
    try:
        return jsonify(rel_service.get_schema_cytoscape_json(schema_id))
    except ValueError as exc:
        return jsonify({"error": str(exc)}), 404


@relationship_bp.route("/api/graph/comparison/<int:comparison_id>")
def api_comparison_graph(comparison_id: int):
    """Return Cytoscape JSON elements with comparison impact overlay."""
    try:
        return jsonify(rel_service.get_comparison_cytoscape_json(comparison_id))
    except ValueError as exc:
        return jsonify({"error": str(exc)}), 404


@relationship_bp.route("/relationships/export/<int:schema_id>/dot")
def export_dot(schema_id: int):
    """Download schema ER graph in Graphviz DOT format."""
    try:
        dot_text = rel_service.export_dot(schema_id)
        return Response(
            dot_text,
            mimetype="text/plain",
            headers={"Content-Disposition": f"attachment; filename=schema_{schema_id}_graph.dot"},
        )
    except ValueError:
        return render_template("errors/404.html"), 404
