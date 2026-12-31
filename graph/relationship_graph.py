"""Builds relationship and comparison-impact overlay graphs."""
from __future__ import annotations

from typing import Any

from graph.schema_graph_builder import SchemaGraphBuilder


class RelationshipGraph:
    """Produces relationship graphs and comparison impact overlays for Cytoscape.js."""

    def __init__(self) -> None:
        self.builder = SchemaGraphBuilder()

    def build_for_schema(self, normalized_schema: dict[str, Any]) -> dict[str, Any]:
        """Return base relationship graph for one schema."""
        return self.builder.build_schema_graph(normalized_schema)

    def build_for_comparison(
        self,
        base_schema: dict[str, Any],
        target_schema: dict[str, Any],
        diff_result: dict[str, Any],
    ) -> dict[str, Any]:
        """Overlay added, deleted, and modified tables/FKs across both schemas."""
        base_graph = self.builder.build_schema_graph(base_schema)
        target_graph = self.builder.build_schema_graph(target_schema)

        added_tbl_names = {t["table_name"] for t in diff_result.get("added_tables", [])}
        deleted_tbl_names = {t["table_name"] for t in diff_result.get("deleted_tables", [])}
        modified_tbl_names = set(diff_result.get("modified_tables", []))

        nodes_by_id: dict[str, dict[str, Any]] = {}
        for node in base_graph["nodes"]:
            nid = node["id"]
            if nid in deleted_tbl_names:
                node["status"] = "deleted"
            elif nid in modified_tbl_names:
                node["status"] = "modified"
            nodes_by_id[nid] = node

        for node in target_graph["nodes"]:
            nid = node["id"]
            if nid in added_tbl_names:
                node["status"] = "added"
                nodes_by_id[nid] = node
            elif nid in modified_tbl_names:
                node["status"] = "modified"
                nodes_by_id[nid] = node
            elif nid not in nodes_by_id:
                nodes_by_id[nid] = node

        removed_rels = {
            (r["source_table"], r["target_table"], tuple(r["source_columns"]))
            for r in diff_result.get("relationship_changes", {}).get("removed_relationships", [])
        }
        added_rels = {
            (r["source_table"], r["target_table"], tuple(r["source_columns"]))
            for r in diff_result.get("relationship_changes", {}).get("added_relationships", [])
        }

        edges: list[dict[str, Any]] = []
        seen_edge_keys: set[tuple[str, str, str]] = set()

        for edge in target_graph["edges"]:
            key = (edge["source"], edge["target"], edge["label"])
            seen_edge_keys.add(key)
            is_added = any(
                edge["source"] == r[0] and edge["target"] == r[1] for r in added_rels
            )
            if is_added and edge["status"] != "orphaned":
                edge["status"] = "added"
            edges.append(edge)

        for idx, rel in enumerate(diff_result.get("relationship_changes", {}).get("removed_relationships", []), start=1):
            label = f"{', '.join(rel['source_columns'])} → {', '.join(rel['target_columns'])} (REMOVED)"
            edges.append(
                {
                    "id": f"removed_rel_{idx}_{rel['source_table']}_{rel['target_table']}",
                    "source": rel["source_table"],
                    "target": rel["target_table"],
                    "label": label,
                    "constraint_name": rel["constraint_name"],
                    "cardinality": "many-to-one",
                    "on_delete": "REMOVED",
                    "is_orphaned": False,
                    "status": "removed",
                }
            )

        return {
            "nodes": list(nodes_by_id.values()),
            "edges": edges,
            "dependency_summary": target_graph["dependency_summary"],
        }
