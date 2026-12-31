"""Exports schema graphs into portable JSON or Graphviz DOT text."""
from __future__ import annotations

import json
from typing import Any


class GraphExporter:
    """Exports relationship and dependency graphs to JSON or DOT format."""

    def to_json(self, cytoscape_payload: dict[str, Any]) -> str:
        """Serialize Cytoscape payload as formatted JSON."""
        return json.dumps(cytoscape_payload, indent=2)

    def to_dot(self, graph_data: dict[str, Any]) -> str:
        """Generate a Graphviz DOT representation of table relationships."""
        lines = ["digraph SchemaGuardER {", '  rankdir=LR;', '  node [shape=box, style=rounded, fontname="IBM Plex Sans"];']
        for node in graph_data.get("nodes", []):
            lines.append(f'  "{node["id"]}" [label="{node["label"]} ({node.get("column_count", 0)} cols)"];')
        for edge in graph_data.get("edges", []):
            style = "dashed" if edge.get("status") in ("removed", "orphaned") else "solid"
            lines.append(f'  "{edge["source"]}" -> "{edge["target"]}" [label="{edge.get("label", "")}", style={style}];')
        lines.append("}")
        return "\n".join(lines)
