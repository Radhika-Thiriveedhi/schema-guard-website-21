"""Evaluates rollback feasibility and identifies non-reversible migration steps."""
from __future__ import annotations

from typing import Any


class RollbackAnalyzer:
    """Assesses whether each schema change can be safely rolled back."""

    def analyze(self, diff_result: dict[str, Any]) -> dict[str, Any]:
        """Classify overall rollback feasibility and produce per-change reversibility notes."""
        notes: list[dict[str, Any]] = []
        has_irreversible = False
        has_conditional = False

        for dt in diff_result.get("deleted_tables", []):
            has_irreversible = True
            notes.append(
                {
                    "table_name": dt["table_name"],
                    "element": dt["table_name"],
                    "status": "IRREVERSIBLE_DATA_LOSS",
                    "detail": (
                        f"Table '{dt['table_name']}' was dropped; rollback DDL can recreate its empty structure, "
                        "but historical row data cannot be restored without a backup snapshot."
                    ),
                }
            )

        for dc in diff_result.get("deleted_columns", []):
            has_irreversible = True
            notes.append(
                {
                    "table_name": dc["table_name"],
                    "element": dc["column_name"],
                    "status": "IRREVERSIBLE_DATA_LOSS",
                    "detail": (
                        f"Column '{dc['table_name']}.{dc['column_name']}' was dropped; re-adding the column during "
                        "rollback yields NULL/default values unless restored from backup."
                    ),
                }
            )

        for mc in diff_result.get("modified_columns", []):
            if mc.get("is_data_loss"):
                has_conditional = True
                notes.append(
                    {
                        "table_name": mc["table_name"],
                        "element": mc["column_name"],
                        "status": "CONDITIONAL_SNAPSHOT_REQUIRED",
                        "detail": (
                            f"Type narrowing/conversion on '{mc['table_name']}.{mc['column_name']}' "
                            f"({mc['old_type']} -> {mc['new_type']}) may truncate values permanently."
                        ),
                    }
                )
            else:
                notes.append(
                    {
                        "table_name": mc["table_name"],
                        "element": mc["column_name"],
                        "status": "REVERSIBLE",
                        "detail": f"Column modification on '{mc['table_name']}.{mc['column_name']}' can be reversed if data remains compatible.",
                    }
                )

        for at in diff_result.get("added_tables", []):
            notes.append(
                {
                    "table_name": at["table_name"],
                    "element": at["table_name"],
                    "status": "REVERSIBLE_IF_EMPTY",
                    "detail": f"Newly created table '{at['table_name']}' can be dropped in rollback (discarding any post-deploy rows).",
                }
            )

        for ac in diff_result.get("added_columns", []):
            notes.append(
                {
                    "table_name": ac["table_name"],
                    "element": ac["column_name"],
                    "status": "REVERSIBLE_IF_UNUSED",
                    "detail": f"Newly added column '{ac['table_name']}.{ac['column_name']}' can be dropped cleanly in rollback.",
                }
            )

        if has_irreversible:
            feasibility = "NON_REVERSIBLE_WITHOUT_BACKUP"
        elif has_conditional:
            feasibility = "PARTIALLY_REVERSIBLE"
        else:
            feasibility = "REVERSIBLE"

        return {
            "feasibility": feasibility,
            "notes": notes,
        }
