"""Compares table constraints (PK, FK, UNIQUE, CHECK) between schema versions."""
from __future__ import annotations

from typing import Any


def _constraint_signature(c: dict[str, Any]) -> tuple[Any, ...]:
    return (
        str(c.get("type", "")).upper(),
        tuple(col.lower() for col in (c.get("columns") or [])),
        (c.get("references_table") or "").lower(),
        tuple(col.lower() for col in (c.get("references_columns") or [])),
        (c.get("expression") or "").strip().lower(),
    )


class ConstraintComparator:
    """Detects added, removed, or modified constraints on shared tables."""

    def compare_table_constraints(self, table_name: str, base_table: dict[str, Any], target_table: dict[str, Any]) -> list[dict[str, Any]]:
        """Compare constraint signatures between base and target versions of a table."""
        base_map = {_constraint_signature(c): c for c in base_table.get("constraints", [])}
        target_map = {_constraint_signature(c): c for c in target_table.get("constraints", [])}
        changes: list[dict[str, Any]] = []

        for sig, old_c in base_map.items():
            if sig not in target_map:
                ctype = old_c.get("type", "CONSTRAINT")
                is_fk = ctype == "FOREIGN KEY"
                is_pk = ctype == "PRIMARY KEY"
                severity = "CRITICAL" if is_pk else ("HIGH" if is_fk else "MEDIUM")
                impact = (
                    f"Removed {ctype} constraint '{old_c['name']}' on '{table_name}' ({', '.join(old_c.get('columns', []))}); "
                    + (
                        "database-enforced referential integrity is no longer guaranteed."
                        if is_fk
                        else "uniqueness/integrity guarantees may no longer be enforced."
                    )
                )
                changes.append(
                    {
                        "table_name": table_name,
                        "constraint_name": old_c["name"],
                        "constraint_type": ctype,
                        "change_type": "REMOVED",
                        "columns": old_c.get("columns", []),
                        "references_table": old_c.get("references_table"),
                        "references_columns": old_c.get("references_columns", []),
                        "on_delete": old_c.get("on_delete"),
                        "expression": old_c.get("expression"),
                        "severity": severity,
                        "is_breaking": is_pk or is_fk,
                        "is_data_loss": False,
                        "impact_summary": impact,
                        "before": old_c,
                        "after": None,
                    }
                )

        for sig, new_c in target_map.items():
            if sig not in base_map:
                ctype = new_c.get("type", "CONSTRAINT")
                severity = "MEDIUM" if ctype in ("FOREIGN KEY", "UNIQUE", "CHECK", "PRIMARY KEY") else "LOW"
                is_breaking = ctype in ("UNIQUE", "FOREIGN KEY", "CHECK", "PRIMARY KEY")
                changes.append(
                    {
                        "table_name": table_name,
                        "constraint_name": new_c["name"],
                        "constraint_type": ctype,
                        "change_type": "ADDED",
                        "columns": new_c.get("columns", []),
                        "references_table": new_c.get("references_table"),
                        "references_columns": new_c.get("references_columns", []),
                        "on_delete": new_c.get("on_delete"),
                        "expression": new_c.get("expression"),
                        "severity": severity,
                        "is_breaking": is_breaking,
                        "is_data_loss": False,
                        "impact_summary": (
                            f"Added {ctype} constraint '{new_c['name']}' on '{table_name}' ({', '.join(new_c.get('columns', []))}); "
                            "verify existing rows satisfy this constraint before applying."
                        ),
                        "before": None,
                        "after": new_c,
                    }
                )

        return changes
