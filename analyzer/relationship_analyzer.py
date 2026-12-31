"""Table relationship and referential integrity analyzer."""
from __future__ import annotations

from collections import defaultdict
from typing import Any


class RelationshipAnalyzer:
    """Maps foreign key edges, outbound/inbound references, and orphaned links."""

    def analyze(self, normalized_schema: dict[str, Any]) -> dict[str, Any]:
        """Build relationship metadata per schema."""
        relationships = normalized_schema.get("relationships", [])
        tables = normalized_schema.get("tables", {})
        inbound_map: dict[str, list[dict[str, Any]]] = defaultdict(list)
        outbound_map: dict[str, list[dict[str, Any]]] = defaultdict(list)
        orphaned: list[dict[str, Any]] = []
        cascade_edges: list[dict[str, Any]] = []

        for rel in relationships:
            outbound_map[rel["source_table"]].append(rel)
            inbound_map[rel["target_table"]].append(rel)
            if rel.get("is_orphaned"):
                orphaned.append(rel)
            if str(rel.get("on_delete", "")).upper() == "CASCADE":
                cascade_edges.append(rel)

        isolated_tables = [
            tbl_name
            for tbl_name in tables
            if not inbound_map.get(tbl_name) and not outbound_map.get(tbl_name)
        ]

        return {
            "total_relationships": len(relationships),
            "relationships": relationships,
            "inbound_by_table": dict(inbound_map),
            "outbound_by_table": dict(outbound_map),
            "orphaned_references": orphaned,
            "cascade_delete_edges": cascade_edges,
            "isolated_tables": isolated_tables,
        }
