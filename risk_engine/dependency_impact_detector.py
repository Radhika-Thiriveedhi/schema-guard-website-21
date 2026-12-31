"""Detects downstream dependency ripple effects across table relationships."""
from __future__ import annotations

from typing import Any

from analyzer.dependency_analyzer import DependencyAnalyzer


class DependencyImpactDetector:
    """Identifies tables, foreign keys, and orphaned references impacted by proposed changes."""

    def __init__(self) -> None:
        self.dependency_analyzer = DependencyAnalyzer()

    def detect(
        self,
        base_schema: dict[str, Any],
        target_schema: dict[str, Any],
        diff_result: dict[str, Any],
    ) -> list[dict[str, Any]]:
        """Evaluate downstream impact on dependent tables and orphaned foreign keys."""
        base_deps = self.dependency_analyzer.analyze(base_schema)
        target_deps = self.dependency_analyzer.analyze(target_schema)
        impacts: list[dict[str, Any]] = []

        changed_tables: set[str] = set()
        for dt in diff_result.get("deleted_tables", []):
            changed_tables.add(dt["table_name"])
        for dc in diff_result.get("deleted_columns", []):
            changed_tables.add(dc["table_name"])
        for mc in diff_result.get("modified_columns", []):
            if mc.get("is_breaking") or mc.get("type_changed") or mc.get("pk_changed"):
                changed_tables.add(mc["table_name"])

        for tbl_name in sorted(changed_tables):
            downstream = base_deps.get("blast_radius", {}).get(tbl_name, [])
            if downstream:
                impacts.append(
                    {
                        "source_table": tbl_name,
                        "impacted_tables": downstream,
                        "severity": "HIGH",
                        "impact_type": "DOWNSTREAM_BLAST_RADIUS",
                        "explanation": (
                            f"Changes to '{tbl_name}' may cascade to dependent child table(s): "
                            f"{', '.join(downstream)}."
                        ),
                    }
                )

        # Flag removed foreign keys explicitly
        for rel in diff_result.get("relationship_changes", {}).get("removed_relationships", []):
            impacts.append(
                {
                    "source_table": rel["source_table"],
                    "impacted_tables": [rel["target_table"]],
                    "severity": "HIGH",
                    "impact_type": "REMOVED_FOREIGN_KEY",
                    "explanation": rel["impact_summary"],
                }
            )

        # Flag orphaned references introduced or remaining in target schema
        for rel in target_schema.get("relationships", []):
            if rel.get("is_orphaned"):
                impacts.append(
                    {
                        "source_table": rel["source_table"],
                        "impacted_tables": [rel["target_table"]],
                        "severity": "CRITICAL",
                        "impact_type": "ORPHANED_REFERENCE",
                        "explanation": (
                            f"Foreign key '{rel['constraint_name']}' on '{rel['source_table']}' points to "
                            f"missing target '{rel['target_table']}'."
                        ),
                    }
                )

        if target_deps.get("has_cycles"):
            impacts.append(
                {
                    "source_table": ", ".join(target_deps["cyclic_tables"]),
                    "impacted_tables": target_deps["cyclic_tables"],
                    "severity": "MEDIUM",
                    "impact_type": "CIRCULAR_DEPENDENCY",
                    "explanation": (
                        f"Circular foreign key dependency detected among: {', '.join(target_deps['cyclic_tables'])}."
                    ),
                }
            )

        return impacts
