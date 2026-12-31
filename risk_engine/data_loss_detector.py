"""Detects changes that carry irreversible or partial data-loss hazards."""
from __future__ import annotations

from typing import Any


class DataLossDetector:
    """Flags dropped tables/columns and narrowing or incompatible type conversions."""

    def detect(self, diff_result: dict[str, Any]) -> list[dict[str, Any]]:
        """Identify every schema modification that could destroy or truncate stored data."""
        risks: list[dict[str, Any]] = []

        for tbl in diff_result.get("deleted_tables", []):
            risks.append(
                {
                    "risk_type": "TABLE_DROP",
                    "severity": "CRITICAL",
                    "table_name": tbl["table_name"],
                    "element_name": tbl["table_name"],
                    "recoverable": False,
                    "title": f"Permanent data loss: table '{tbl['table_name']}' removed",
                    "explanation": (
                        f"Dropping '{tbl['table_name']}' erases all {tbl['column_count']} columns and every stored row. "
                        "Rollback requires restoring from backup or pre-migration archive."
                    ),
                }
            )

        for col in diff_result.get("deleted_columns", []):
            risks.append(
                {
                    "risk_type": "COLUMN_DROP",
                    "severity": "HIGH" if not col.get("was_primary_key") else "CRITICAL",
                    "table_name": col["table_name"],
                    "element_name": col["column_name"],
                    "recoverable": False,
                    "title": f"Data loss: column '{col['table_name']}.{col['column_name']}' ({col['raw_type']}) removed",
                    "explanation": (
                        f"All values stored in '{col['table_name']}.{col['column_name']}' will be discarded permanently "
                        "when dropped. A rollback script can re-add the column definition, not its historical data."
                    ),
                }
            )

        for mc in diff_result.get("modified_columns", []):
            if mc.get("is_data_loss"):
                risk_type = "TYPE_NARROWING" if mc.get("type_status") == "NARROWING" else "INCOMPATIBLE_TYPE_CONVERSION"
                risks.append(
                    {
                        "risk_type": risk_type,
                        "severity": mc["severity"],
                        "table_name": mc["table_name"],
                        "element_name": mc["column_name"],
                        "recoverable": False,
                        "title": (
                            f"Truncation / conversion loss on '{mc['table_name']}.{mc['column_name']}' "
                            f"({mc['old_type']} -> {mc['new_type']})"
                        ),
                        "explanation": mc["impact_summary"],
                    }
                )

        return risks
