"""Constructs raw node and edge graph data from normalized schema dictionaries."""
from __future__ import annotations

from typing import Any

from analyzer.dependency_analyzer import DependencyAnalyzer


class SchemaGraphBuilder:
    """Builds rich node & edge models representing tables and foreign key connections."""

    def __init__(self) -> None:
        self.dependency_analyzer = DependencyAnalyzer()

    def build_schema_graph(self, normalized_schema: dict[str, Any]) -> dict[str, Any]:
        """Build node/edge payloads for a single schema snapshot."""
        tables = normalized_schema.get("tables", {})
        relationships = normalized_schema.get("relationships", [])
        deps = self.dependency_analyzer.analyze(normalized_schema)
        metrics_by_table = {m["table_name"]: m for m in deps.get("table_metrics", [])}

        nodes: list[dict[str, Any]] = []
        edges: list[dict[str, Any]] = []

        for tbl_name, tbl in tables.items():
            m = metrics_by_table.get(tbl_name, {})
            cols = tbl.get("columns", [])
            nodes.append(
                {
                    "id": tbl_name,
                    "label": tbl_name,
                    "column_count": len(cols),
                    "primary_key": tbl.get("primary_key", []),
                    "foreign_key_count": len(tbl.get("foreign_keys", [])),
                    "fan_in": m.get("fan_in", 0),
                    "fan_out": m.get("fan_out", 0),
                    "blast_radius_count": m.get("blast_radius_count", 0),
                    "status": "normal",
                    "columns_preview": [
                        {
                            "name": c["name"],
                            "type": c["raw_type"],
                            "pk": c["is_primary_key"],
                            "nullable": c["nullable"],
                        }
                        for c in cols[:10]
                    ],
                }
            )

        existing_nodes = set(tables.keys())
        for idx, rel in enumerate(relationships, start=1):
            src = rel["source_table"]
            tgt = rel["target_table"]
            if tgt not in existing_nodes:
                # Include phantom orphaned target node so the user visually sees broken FKs!
                existing_nodes.add(tgt)
                nodes.append(
                    {
                        "id": tgt,
                        "label": f"{tgt} (MISSING)",
                        "column_count": 0,
                        "primary_key": [],
                        "foreign_key_count": 0,
                        "fan_in": 1,
                        "fan_out": 0,
                        "blast_radius_count": 0,
                        "status": "orphaned_target",
                        "columns_preview": [],
                    }
                )
            edges.append(
                {
                    "id": f"rel_{idx}_{src}_{tgt}",
                    "source": src,
                    "target": tgt,
                    "label": f"{', '.join(rel['source_columns'])} → {', '.join(rel['target_columns'])}",
                    "constraint_name": rel["constraint_name"],
                    "cardinality": rel["cardinality"],
                    "on_delete": rel["on_delete"],
                    "is_orphaned": bool(rel.get("is_orphaned", False)),
                    "status": "orphaned" if rel.get("is_orphaned") else "active",
                }
            )

        return {"nodes": nodes, "edges": edges, "dependency_summary": deps}
