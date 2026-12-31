"""Schema structure and constraint recommendations."""
from __future__ import annotations

from typing import Any


class SchemaRecommendations:
    """Generates structural and referential integrity recommendations."""

    def suggest(self, diff_result: dict[str, Any], dependency_impacts: list[dict[str, Any]]) -> list[dict[str, Any]]:
        """Suggest improvements for constraint removals, orphaned references, and indexing."""
        recs: list[dict[str, Any]] = []

        for con in diff_result.get("constraint_changes", []):
            if con["constraint_type"] == "FOREIGN KEY" and con["change_type"] == "REMOVED":
                recs.append(
                    {
                        "category": "REFERENTIAL_INTEGRITY",
                        "priority": "HIGH",
                        "table_name": con["table_name"],
                        "title": f"Review removal of foreign key '{con['constraint_name']}'",
                        "recommendation": (
                            f"Removing the foreign key on '{con['table_name']}({', '.join(con['columns'])})' shifts "
                            "referential integrity entirely to application code. If decoupling microservices, add a "
                            "scheduled orphan-audit check or retain an index on the column."
                        ),
                        "pattern": "Integrity Governance",
                    }
                )
            elif con["constraint_type"] == "UNIQUE" and con["change_type"] == "ADDED":
                recs.append(
                    {
                        "category": "CONSTRAINTS",
                        "priority": "MEDIUM",
                        "table_name": con["table_name"],
                        "title": f"Pre-check duplicates before adding UNIQUE '{con['constraint_name']}'",
                        "recommendation": (
                            f"Run `SELECT {', '.join(con['columns'])}, COUNT(*) FROM {con['table_name']} "
                            f"GROUP BY {', '.join(con['columns'])} HAVING COUNT(*) > 1;` before applying the migration."
                        ),
                        "pattern": "Pre-Migration Audit",
                    }
                )

        for dep in dependency_impacts:
            if dep.get("impact_type") == "ORPHANED_REFERENCE":
                recs.append(
                    {
                        "category": "ORPHANED_REFERENCE",
                        "priority": "CRITICAL",
                        "table_name": dep["source_table"],
                        "title": f"Fix broken foreign key target on '{dep['source_table']}'",
                        "recommendation": dep["explanation"] + " Create the referenced table or update the FOREIGN KEY clause before migration.",
                        "pattern": "DDL Repair",
                    }
                )

        return recs
