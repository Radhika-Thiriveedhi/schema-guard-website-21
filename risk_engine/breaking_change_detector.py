"""Detects potentially breaking changes from schema diffs."""
from __future__ import annotations

from typing import Any


class BreakingChangeDetector:
    """Identifies changes likely to break running applications, ORM models, or queries."""

    def detect(self, diff_result: dict[str, Any]) -> list[dict[str, Any]]:
        """Extract and enrich all breaking change findings from a schema diff."""
        findings: list[dict[str, Any]] = []

        for tbl in diff_result.get("deleted_tables", []):
            findings.append(
                {
                    "category": "DELETED_TABLE",
                    "severity": "CRITICAL",
                    "table_name": tbl["table_name"],
                    "element_name": tbl["table_name"],
                    "title": f"Table '{tbl['table_name']}' dropped",
                    "explanation": tbl["impact_summary"],
                    "affected_operations": ["SELECT", "INSERT", "UPDATE", "DELETE", "FOREIGN KEY REFERENCES"],
                }
            )

        for col in diff_result.get("deleted_columns", []):
            findings.append(
                {
                    "category": "DELETED_COLUMN",
                    "severity": col["severity"],
                    "table_name": col["table_name"],
                    "element_name": col["column_name"],
                    "title": f"Column '{col['table_name']}.{col['column_name']}' deleted",
                    "explanation": col["impact_summary"],
                    "affected_operations": ["SELECT", "INSERT", "UPDATE", "ORM MAPPINGS"],
                }
            )

        for col in diff_result.get("added_columns", []):
            if col.get("unsafe_not_null"):
                findings.append(
                    {
                        "category": "ADDED_NOT_NULL_NO_DEFAULT",
                        "severity": "HIGH",
                        "table_name": col["table_name"],
                        "element_name": col["column_name"],
                        "title": f"NOT NULL column '{col['table_name']}.{col['column_name']}' added without DEFAULT",
                        "explanation": col["impact_summary"],
                        "affected_operations": ["INSERT (older app versions)", "MIGRATION EXECUTION ON NON-EMPTY TABLE"],
                    }
                )

        for mc in diff_result.get("modified_columns", []):
            if not mc.get("is_breaking"):
                continue
            ops = ["SELECT", "INSERT", "UPDATE"]
            if mc.get("type_changed"):
                ops.append("JOIN / INDEX LOOKUP")
            findings.append(
                {
                    "category": "MODIFIED_COLUMN_BREAKING",
                    "severity": mc["severity"],
                    "table_name": mc["table_name"],
                    "element_name": mc["column_name"],
                    "title": f"Breaking change on '{mc['table_name']}.{mc['column_name']}'",
                    "explanation": mc["impact_summary"],
                    "affected_operations": ops,
                }
            )

        for con in diff_result.get("constraint_changes", []):
            if con.get("is_breaking"):
                findings.append(
                    {
                        "category": f"{con['change_type']}_{con['constraint_type'].replace(' ', '_')}",
                        "severity": con["severity"],
                        "table_name": con["table_name"],
                        "element_name": con["constraint_name"],
                        "title": f"{con['change_type'].title()} {con['constraint_type']} constraint '{con['constraint_name']}'",
                        "explanation": con["impact_summary"],
                        "affected_operations": ["REFERENTIAL INTEGRITY" if con["constraint_type"] == "FOREIGN KEY" else "WRITE VALIDATION"],
                    }
                )

        return findings
