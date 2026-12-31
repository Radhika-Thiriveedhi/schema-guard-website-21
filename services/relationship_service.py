"""Service for schema relationship, dependency order, and Cytoscape graph payloads."""
from __future__ import annotations

from typing import Any, Optional

from analyzer.dependency_analyzer import DependencyAnalyzer
from analyzer.relationship_analyzer import RelationshipAnalyzer
from graph.dependency_graph import DependencyGraph
from graph.graph_exporter import GraphExporter
from graph.graph_serializer import GraphSerializer
from graph.relationship_graph import RelationshipGraph
from models.comparison_model import ComparisonModel
from models.schema_model import SchemaModel


class RelationshipService:
    """Provides relationship inventories, dependency analysis, and serialized Cytoscape graphs."""

    def __init__(self) -> None:
        self.rel_analyzer = RelationshipAnalyzer()
        self.dep_analyzer = DependencyAnalyzer()
        self.rel_graph = RelationshipGraph()
        self.dep_graph = DependencyGraph()
        self.serializer = GraphSerializer()
        self.exporter = GraphExporter()

    def get_schema_relationship_context(self, schema_id: int) -> Optional[dict[str, Any]]:
        """Analyze foreign key relationships and dependency tiers for a schema."""
        schema = SchemaModel.get_by_id(schema_id)
        if not schema:
            return None
        norm = schema["normalized"]
        return {
            "schema": schema,
            "relationship_analysis": self.rel_analyzer.analyze(norm),
            "dependency_graph": self.dep_graph.build(norm),
        }

    def get_schema_cytoscape_json(self, schema_id: int) -> dict[str, Any]:
        """Build serialized Cytoscape graph JSON for a single schema."""
        schema = SchemaModel.get_by_id(schema_id)
        if not schema:
            raise ValueError("Schema not found.")
        raw_graph = self.rel_graph.build_for_schema(schema["normalized"])
        payload = self.serializer.to_cytoscape(raw_graph)
        payload["mode"] = "schema"
        payload["title"] = f"{schema['project_name']} · {schema['version_label']}"
        return payload

    def get_comparison_cytoscape_json(self, comparison_id: int) -> dict[str, Any]:
        """Build serialized Cytoscape impact-overlay graph JSON for a comparison."""
        comp = ComparisonModel.get_by_id(comparison_id)
        if not comp:
            raise ValueError("Comparison not found.")
        base = SchemaModel.get_by_id(comp["base_schema_id"])
        target = SchemaModel.get_by_id(comp["target_schema_id"])
        if not base or not target:
            raise ValueError("Related schemas not found.")
        raw_graph = self.rel_graph.build_for_comparison(base["normalized"], target["normalized"], comp["diff_summary"])
        payload = self.serializer.to_cytoscape(raw_graph)
        payload["mode"] = "comparison"
        payload["title"] = comp["comparison_title"]
        return payload

    def export_dot(self, schema_id: int) -> str:
        """Export a schema relationship graph as Graphviz DOT."""
        schema = SchemaModel.get_by_id(schema_id)
        if not schema:
            raise ValueError("Schema not found.")
        raw_graph = self.rel_graph.build_for_schema(schema["normalized"])
        return self.exporter.to_dot(raw_graph)
