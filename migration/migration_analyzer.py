"""Orders and categorizes migration operations safely using dependency order."""
from __future__ import annotations

from typing import Any

from analyzer.dependency_analyzer import DependencyAnalyzer


class MigrationAnalyzer:
    """Plans safe ordering of DDL operations before SQL emission."""

    def __init__(self) -> None:
        self.dependency_analyzer = DependencyAnalyzer()

    def build_execution_plan(
        self,
        base_schema: dict[str, Any],
        target_schema: dict[str, Any],
        diff_result: dict[str, Any],
    ) -> dict[str, Any]:
        """Sequence schema changes to respect foreign-key creation and drop dependencies."""
        target_deps = self.dependency_analyzer.analyze(target_schema)
        base_deps = self.dependency_analyzer.analyze(base_schema)

        create_order = target_deps.get("creation_order", [])
        drop_order = base_deps.get("drop_order", [])

        added_by_name = {t["table_name"]: t for t in diff_result.get("added_tables", [])}
        ordered_added = [added_by_name[name] for name in create_order if name in added_by_name]
        for t in diff_result.get("added_tables", []):
            if t not in ordered_added:
                ordered_added.append(t)

        deleted_by_name = {t["table_name"]: t for t in diff_result.get("deleted_tables", [])}
        ordered_deleted = [deleted_by_name[name] for name in drop_order if name in deleted_by_name]
        for t in diff_result.get("deleted_tables", []):
            if t not in ordered_deleted:
                ordered_deleted.append(t)

        steps: list[dict[str, Any]] = []
        for con in diff_result.get("constraint_changes", []):
            if con["change_type"] == "REMOVED":
                steps.append({"phase": "1. Drop Obsolete Constraints", "action": "DROP_CONSTRAINT", "target": con["table_name"], "detail": con["constraint_name"], "risk": con["severity"]})

        for tbl in ordered_added:
            steps.append({"phase": "2. Create New Tables", "action": "CREATE_TABLE", "target": tbl["table_name"], "detail": f"{tbl['column_count']} columns", "risk": "LOW"})

        for col in diff_result.get("added_columns", []):
            steps.append({"phase": "3. Add New Columns", "action": "ADD_COLUMN", "target": col["table_name"], "detail": f"{col['column_name']} {col['raw_type']}", "risk": col["severity"]})

        for mc in diff_result.get("modified_columns", []):
            steps.append({"phase": "4. Alter Modified Columns", "action": "ALTER_COLUMN", "target": mc["table_name"], "detail": f"{mc['column_name']}: {mc['old_type']} -> {mc['new_type']}", "risk": mc["severity"]})

        for con in diff_result.get("constraint_changes", []):
            if con["change_type"] == "ADDED":
                steps.append({"phase": "5. Enforce New Constraints", "action": "ADD_CONSTRAINT", "target": con["table_name"], "detail": con["constraint_name"], "risk": con["severity"]})

        for idx in diff_result.get("index_changes", []):
            steps.append({"phase": "6. Update Indexes", "action": f"{idx['change_type']}_INDEX", "target": idx["table_name"], "detail": idx["index_name"], "risk": idx["severity"]})

        for dc in diff_result.get("deleted_columns", []):
            steps.append({"phase": "7. Drop Removed Columns", "action": "DROP_COLUMN", "target": dc["table_name"], "detail": f"{dc['column_name']} ({dc['raw_type']})", "risk": dc["severity"]})

        for dt in ordered_deleted:
            steps.append({"phase": "8. Drop Removed Tables", "action": "DROP_TABLE", "target": dt["table_name"], "detail": f"{dt['column_count']} columns", "risk": "CRITICAL"})

        return {
            "ordered_added_tables": ordered_added,
            "ordered_deleted_tables": ordered_deleted,
            "steps": steps,
            "total_steps": len(steps),
        }
