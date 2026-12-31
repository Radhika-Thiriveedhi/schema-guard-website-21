"""Compares foreign key relationships across two schema versions."""
from __future__ import annotations

from typing import Any


def _rel_sig(rel: dict[str, Any]) -> tuple[Any, ...]:
    return (
        rel.get("source_table", "").lower(),
        tuple(c.lower() for c in rel.get("source_columns", [])),
        rel.get("target_table", "").lower(),
        tuple(c.lower() for c in rel.get("target_columns", [])),
    )


class RelationshipComparator:
    """Identifies added, removed, and modified foreign key relationships."""

    def compare(self, base_schema: dict[str, Any], target_schema: dict[str, Any]) -> dict[str, Any]:
        """Compare relationship lists between base and target schemas."""
        base_rels = {_rel_sig(r): r for r in base_schema.get("relationships", [])}
        target_rels = {_rel_sig(r): r for r in target_schema.get("relationships", [])}

        removed: list[dict[str, Any]] = []
        added: list[dict[str, Any]] = []
        modified: list[dict[str, Any]] = []

        for sig, old_r in base_rels.items():
            if sig not in target_rels:
                removed.append(
                    {
                        "constraint_name": old_r["constraint_name"],
                        "source_table": old_r["source_table"],
                        "source_columns": old_r["source_columns"],
                        "target_table": old_r["target_table"],
                        "target_columns": old_r["target_columns"],
                        "change_type": "REMOVED",
                        "severity": "HIGH",
                        "impact_summary": (
                            f"Removed foreign key relationship {old_r['source_table']}({', '.join(old_r['source_columns'])}) "
                            f"-> {old_r['target_table']}({', '.join(old_r['target_columns'])})."
                        ),
                    }
                )
            else:
                new_r = target_rels[sig]
                if (old_r.get("on_delete") != new_r.get("on_delete")) or (old_r.get("on_update") != new_r.get("on_update")):
                    modified.append(
                        {
                            "constraint_name": new_r["constraint_name"],
                            "source_table": new_r["source_table"],
                            "target_table": new_r["target_table"],
                            "old_on_delete": old_r.get("on_delete"),
                            "new_on_delete": new_r.get("on_delete"),
                            "change_type": "MODIFIED",
                            "severity": "MEDIUM",
                            "impact_summary": (
                                f"Changed ON DELETE rule on {new_r['source_table']} -> {new_r['target_table']} "
                                f"from {old_r.get('on_delete')} to {new_r.get('on_delete')}."
                            ),
                        }
                    )

        for sig, new_r in target_rels.items():
            if sig not in base_rels:
                added.append(
                    {
                        "constraint_name": new_r["constraint_name"],
                        "source_table": new_r["source_table"],
                        "source_columns": new_r["source_columns"],
                        "target_table": new_r["target_table"],
                        "target_columns": new_r["target_columns"],
                        "change_type": "ADDED",
                        "severity": "HIGH" if new_r.get("is_orphaned") else "MEDIUM",
                        "is_orphaned": bool(new_r.get("is_orphaned", False)),
                        "impact_summary": (
                            f"Added foreign key relationship {new_r['source_table']}({', '.join(new_r['source_columns'])}) "
                            f"-> {new_r['target_table']}({', '.join(new_r['target_columns'])})."
                        ),
                    }
                )

        return {
            "removed_relationships": removed,
            "added_relationships": added,
            "modified_relationships": modified,
            "all_changes": removed + added + modified,
        }
