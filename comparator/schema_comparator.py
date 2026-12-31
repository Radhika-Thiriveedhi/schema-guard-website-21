"""Core schema-to-schema structural comparator."""
from __future__ import annotations

from typing import Any

from comparator.added_table_detector import AddedTableDetector
from comparator.deleted_table_detector import DeletedTableDetector
from comparator.relationship_comparator import RelationshipComparator
from comparator.table_comparator import TableComparator


class SchemaComparator:
    """Compares two normalized schema versions and produces structured change inventories."""

    def __init__(self) -> None:
        self.added_table_detector = AddedTableDetector()
        self.deleted_table_detector = DeletedTableDetector()
        self.table_comparator = TableComparator()
        self.relationship_comparator = RelationshipComparator()

    def compare(self, base_schema: dict[str, Any], target_schema: dict[str, Any]) -> dict[str, Any]:
        """Compare base_schema -> target_schema and return detailed diff sections."""
        base_tables = base_schema.get("tables", {})
        target_tables = target_schema.get("tables", {})

        added_tables = self.added_table_detector.detect(base_tables, target_tables)
        deleted_tables = self.deleted_table_detector.detect(base_tables, target_tables)

        base_by_lower = {k.lower(): (k, v) for k, v in base_tables.items()}
        target_by_lower = {k.lower(): (k, v) for k, v in target_tables.items()}
        shared_keys = sorted(set(base_by_lower.keys()) & set(target_by_lower.keys()))

        added_columns: list[dict[str, Any]] = []
        deleted_columns: list[dict[str, Any]] = []
        modified_columns: list[dict[str, Any]] = []
        constraint_changes: list[dict[str, Any]] = []
        index_changes: list[dict[str, Any]] = []
        modified_tables: list[str] = []
        unchanged_tables: list[str] = []

        for key in shared_keys:
            _, b_tbl = base_by_lower[key]
            t_name, t_tbl = target_by_lower[key]
            tbl_diff = self.table_comparator.compare_table(t_name, b_tbl, t_tbl)
            if tbl_diff["has_changes"]:
                modified_tables.append(t_name)
            else:
                unchanged_tables.append(t_name)
            added_columns.extend(tbl_diff["added_columns"])
            deleted_columns.extend(tbl_diff["deleted_columns"])
            modified_columns.extend(tbl_diff["modified_columns"])
            constraint_changes.extend(tbl_diff["constraint_changes"])
            index_changes.extend(tbl_diff["index_changes"])

        rel_diff = self.relationship_comparator.compare(base_schema, target_schema)

        change_items = self._flatten_change_items(
            added_tables,
            deleted_tables,
            added_columns,
            deleted_columns,
            modified_columns,
            constraint_changes,
            index_changes,
            rel_diff["all_changes"],
        )

        counts = {
            "added_tables": len(added_tables),
            "deleted_tables": len(deleted_tables),
            "modified_tables": len(modified_tables),
            "unchanged_tables": len(unchanged_tables),
            "added_columns": len(added_columns),
            "deleted_columns": len(deleted_columns),
            "modified_columns": len(modified_columns),
            "constraint_changes": len(constraint_changes),
            "index_changes": len(index_changes),
            "relationship_changes": len(rel_diff["all_changes"]),
            "total_changes": len(change_items),
        }

        return {
            "base_schema_name": base_schema.get("schema_name", "base"),
            "target_schema_name": target_schema.get("schema_name", "target"),
            "dialect": target_schema.get("dialect") or base_schema.get("dialect", "postgres"),
            "added_tables": added_tables,
            "deleted_tables": deleted_tables,
            "modified_tables": modified_tables,
            "unchanged_tables": unchanged_tables,
            "added_columns": added_columns,
            "deleted_columns": deleted_columns,
            "modified_columns": modified_columns,
            "constraint_changes": constraint_changes,
            "index_changes": index_changes,
            "relationship_changes": rel_diff,
            "change_items": change_items,
            "counts": counts,
        }

    def _flatten_change_items(
        self,
        added_tables: list[dict[str, Any]],
        deleted_tables: list[dict[str, Any]],
        added_columns: list[dict[str, Any]],
        deleted_columns: list[dict[str, Any]],
        modified_columns: list[dict[str, Any]],
        constraint_changes: list[dict[str, Any]],
        index_changes: list[dict[str, Any]],
        relationship_changes: list[dict[str, Any]],
    ) -> list[dict[str, Any]]:
        items: list[dict[str, Any]] = []

        for t in added_tables:
            items.append(
                {
                    "category": "TABLE",
                    "change_type": "ADDED_TABLE",
                    "table_name": t["table_name"],
                    "element_name": t["table_name"],
                    "before_value": "—",
                    "after_value": f"{t['column_count']} columns",
                    "severity": t["severity"],
                    "is_breaking": False,
                    "is_data_loss": False,
                    "impact_summary": t["impact_summary"],
                    "details": t,
                }
            )
        for t in deleted_tables:
            items.append(
                {
                    "category": "TABLE",
                    "change_type": "DELETED_TABLE",
                    "table_name": t["table_name"],
                    "element_name": t["table_name"],
                    "before_value": f"{t['column_count']} columns",
                    "after_value": "DROPPED",
                    "severity": t["severity"],
                    "is_breaking": True,
                    "is_data_loss": True,
                    "impact_summary": t["impact_summary"],
                    "details": t,
                }
            )
        for c in added_columns:
            items.append(
                {
                    "category": "COLUMN",
                    "change_type": "ADDED_COLUMN",
                    "table_name": c["table_name"],
                    "element_name": c["column_name"],
                    "before_value": "—",
                    "after_value": f"{c['raw_type']} ({'NULL' if c['nullable'] else 'NOT NULL'})",
                    "severity": c["severity"],
                    "is_breaking": c["is_breaking"],
                    "is_data_loss": False,
                    "impact_summary": c["impact_summary"],
                    "details": c,
                }
            )
        for c in deleted_columns:
            items.append(
                {
                    "category": "COLUMN",
                    "change_type": "DELETED_COLUMN",
                    "table_name": c["table_name"],
                    "element_name": c["column_name"],
                    "before_value": c["raw_type"],
                    "after_value": "DROPPED",
                    "severity": c["severity"],
                    "is_breaking": True,
                    "is_data_loss": True,
                    "impact_summary": c["impact_summary"],
                    "details": c,
                }
            )
        for c in modified_columns:
            before_str = f"{c['old_type']} ({'NULL' if c['old_col']['nullable'] else 'NOT NULL'})"
            after_str = f"{c['new_type']} ({'NULL' if c['new_col']['nullable'] else 'NOT NULL'})"
            items.append(
                {
                    "category": "COLUMN",
                    "change_type": "MODIFIED_COLUMN",
                    "table_name": c["table_name"],
                    "element_name": c["column_name"],
                    "before_value": before_str,
                    "after_value": after_str,
                    "severity": c["severity"],
                    "is_breaking": c["is_breaking"],
                    "is_data_loss": c["is_data_loss"],
                    "impact_summary": c["impact_summary"],
                    "details": c,
                }
            )
        for con in constraint_changes:
            items.append(
                {
                    "category": "CONSTRAINT",
                    "change_type": f"{con['change_type']}_{con['constraint_type'].replace(' ', '_')}",
                    "table_name": con["table_name"],
                    "element_name": con["constraint_name"],
                    "before_value": con["constraint_type"] if con["change_type"] == "REMOVED" else "—",
                    "after_value": con["constraint_type"] if con["change_type"] == "ADDED" else "REMOVED",
                    "severity": con["severity"],
                    "is_breaking": con["is_breaking"],
                    "is_data_loss": False,
                    "impact_summary": con["impact_summary"],
                    "details": con,
                }
            )
        for idx in index_changes:
            items.append(
                {
                    "category": "INDEX",
                    "change_type": f"{idx['change_type']}_INDEX",
                    "table_name": idx["table_name"],
                    "element_name": idx["index_name"],
                    "before_value": ", ".join(idx["columns"]) if idx["change_type"] == "REMOVED" else "—",
                    "after_value": ", ".join(idx["columns"]) if idx["change_type"] == "ADDED" else "REMOVED",
                    "severity": idx["severity"],
                    "is_breaking": False,
                    "is_data_loss": False,
                    "impact_summary": idx["impact_summary"],
                    "details": idx,
                }
            )
        for rel in relationship_changes:
            items.append(
                {
                    "category": "RELATIONSHIP",
                    "change_type": f"{rel['change_type']}_RELATIONSHIP",
                    "table_name": rel["source_table"],
                    "element_name": rel["constraint_name"],
                    "before_value": f"-> {rel['target_table']}" if rel["change_type"] != "ADDED" else "—",
                    "after_value": f"-> {rel['target_table']}" if rel["change_type"] != "REMOVED" else "REMOVED",
                    "severity": rel["severity"],
                    "is_breaking": rel["change_type"] == "REMOVED",
                    "is_data_loss": False,
                    "impact_summary": rel["impact_summary"],
                    "details": rel,
                }
            )

        return items
