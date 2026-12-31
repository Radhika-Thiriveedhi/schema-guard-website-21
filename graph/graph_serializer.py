"""Serializes SchemaGuard graph structures into Cytoscape.js element format."""
from __future__ import annotations

from typing import Any


class GraphSerializer:
    """Transforms internal nodes/edges dictionaries into Cytoscape.js JSON payloads."""

    def to_cytoscape(self, graph_data: dict[str, Any]) -> dict[str, Any]:
        """Return Cytoscape-compatible elements array and metadata."""
        cy_nodes: list[dict[str, Any]] = []
        cy_edges: list[dict[str, Any]] = []

        for node in graph_data.get("nodes", []):
            cy_nodes.append(
                {
                    "data": {
                        "id": node["id"],
                        "label": node["label"],
                        "column_count": node.get("column_count", 0),
                        "primary_key": ", ".join(node.get("primary_key", [])) or "None",
                        "foreign_key_count": node.get("foreign_key_count", 0),
                        "fan_in": node.get("fan_in", 0),
                        "fan_out": node.get("fan_out", 0),
                        "blast_radius_count": node.get("blast_radius_count", 0),
                        "status": node.get("status", "normal"),
                        "columns_preview": node.get("columns_preview", []),
                    }
                }
            )

        for edge in graph_data.get("edges", []):
            cy_edges.append(
                {
                    "data": {
                        "id": edge["id"],
                        "source": edge["source"],
                        "target": edge["target"],
                        "label": edge.get("label", ""),
                        "constraint_name": edge.get("constraint_name", ""),
                        "cardinality": edge.get("cardinality", "many-to-one"),
                        "on_delete": edge.get("on_delete", "NO ACTION"),
                        "is_orphaned": edge.get("is_orphaned", False),
                        "status": edge.get("status", "active"),
                    }
                }
            )

        return {
            "elements": {"nodes": cy_nodes, "edges": cy_edges},
            "stats": {
                "node_count": len(cy_nodes),
                "edge_count": len(cy_edges),
            },
            "dependency_summary": graph_data.get("dependency_summary", {}),
        }
