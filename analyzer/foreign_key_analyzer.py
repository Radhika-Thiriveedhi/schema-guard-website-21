"""Foreign key structural and type-consistency analyzer."""
from __future__ import annotations

from typing import Any


class ForeignKeyAnalyzer:
    """Inspects foreign keys for orphaned targets and column type mismatches."""

    def analyze(self, normalized_schema: dict[str, Any]) -> dict[str, Any]:
        """Validate all foreign key definitions against target tables and columns."""
        tables = normalized_schema.get("tables", {})
        type_mismatches: list[dict[str, Any]] = []
        orphaned_fks: list[dict[str, Any]] = []
        all_fks: list[dict[str, Any]] = []

        for tbl_name, tbl in tables.items():
            src_col_map = {c["name"]: c for c in tbl.get("columns", [])}
            for fk in tbl.get("foreign_keys", []):
                target_tbl_name = fk.get("references_table", "")
                target_tbl = tables.get(target_tbl_name)
                fk_entry = dict(fk, source_table=tbl_name)
                all_fks.append(fk_entry)

                if target_tbl is None:
                    orphaned_fks.append(
                        {
                            "source_table": tbl_name,
                            "constraint_name": fk["name"],
                            "target_table": target_tbl_name,
                            "reason": f"Referenced table '{target_tbl_name}' does not exist in this schema.",
                        }
                    )
                    continue

                tgt_col_map = {c["name"]: c for c in target_tbl.get("columns", [])}
                for s_col, t_col in zip(fk.get("columns", []), fk.get("references_columns", [])):
                    if t_col not in tgt_col_map:
                        orphaned_fks.append(
                            {
                                "source_table": tbl_name,
                                "constraint_name": fk["name"],
                                "target_table": target_tbl_name,
                                "reason": f"Referenced column '{target_tbl_name}.{t_col}' does not exist.",
                            }
                        )
                    elif s_col in src_col_map:
                        src_type = src_col_map[s_col].get("base_type")
                        tgt_type = tgt_col_map[t_col].get("base_type")
                        if src_type != tgt_type:
                            type_mismatches.append(
                                {
                                    "source_table": tbl_name,
                                    "source_column": s_col,
                                    "source_type": src_col_map[s_col].get("raw_type"),
                                    "target_table": target_tbl_name,
                                    "target_column": t_col,
                                    "target_type": tgt_col_map[t_col].get("raw_type"),
                                    "constraint_name": fk["name"],
                                }
                            )

        return {
            "total_foreign_keys": len(all_fks),
            "foreign_keys": all_fks,
            "orphaned_foreign_keys": orphaned_fks,
            "type_mismatches": type_mismatches,
        }
