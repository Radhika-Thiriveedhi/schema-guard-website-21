"""Generates reverse/rollback SQL previews with explicit data-loss caveats."""
from __future__ import annotations

from typing import Any

from migration.migration_generator import MigrationGenerator
from migration.rollback_analyzer import RollbackAnalyzer
from utils.security import quote_identifier


class RollbackGenerator:
    """Produces possible rollback DDL scripts and annotates non-reversible steps."""

    def __init__(self) -> None:
        self.rollback_analyzer = RollbackAnalyzer()
        self.migration_generator = MigrationGenerator()

    def generate(
        self,
        base_schema: dict[str, Any],
        target_schema: dict[str, Any],
        diff_result: dict[str, Any],
        dialect: str = "postgres",
    ) -> dict[str, Any]:
        """Generate rollback SQL plus feasibility analysis."""
        analysis = self.rollback_analyzer.analyze(diff_result)
        base_tables = base_schema.get("tables", {})
        d = (dialect or "postgres").lower()

        lines: list[str] = [
            "-- ============================================================================",
            f"-- SchemaGuard Proposed Rollback Script ({d.upper()})",
            f"-- Rollback Feasibility: {analysis['feasibility']}",
            "-- NOTICE: A rollback cannot restore dropped/truncated data without a pre-migration backup.",
            "-- ============================================================================",
            "",
        ]

        if not diff_result.get("change_items"):
            lines.append("-- No schema changes to roll back.")
            return {"rollback_sql": "\n".join(lines), "analysis": analysis}

        # Reverse added indexes
        added_idxs = [i for i in diff_result.get("index_changes", []) if i["change_type"] == "ADDED"]
        if added_idxs:
            lines.append("-- [Rollback 1] Drop newly added indexes")
            for idx in added_idxs:
                idx_q = quote_identifier(idx["index_name"], d)
                tbl_q = quote_identifier(idx["table_name"], d)
                lines.append(f"DROP INDEX {idx_q} ON {tbl_q};" if d == "mysql" else f"DROP INDEX IF EXISTS {idx_q};")
            lines.append("")

        # Reverse added constraints
        added_cons = [c for c in diff_result.get("constraint_changes", []) if c["change_type"] == "ADDED"]
        if added_cons:
            lines.append("-- [Rollback 2] Drop newly added constraints")
            for con in added_cons:
                tbl_q = quote_identifier(con["table_name"], d)
                cname_q = quote_identifier(con["constraint_name"], d)
                if d == "sqlite":
                    lines.append(f"-- SQLite notice: reversing constraint '{con['constraint_name']}' requires table rebuild.")
                elif d == "mysql" and con["constraint_type"] == "FOREIGN KEY":
                    lines.append(f"ALTER TABLE {tbl_q} DROP FOREIGN KEY {cname_q};")
                else:
                    lines.append(f"ALTER TABLE {tbl_q} DROP CONSTRAINT IF EXISTS {cname_q};")
            lines.append("")

        # Reverse added columns
        added_cols = diff_result.get("added_columns", [])
        if added_cols:
            lines.append("-- [Rollback 3] Drop newly added columns")
            for ac in added_cols:
                tbl_q = quote_identifier(ac["table_name"], d)
                col_q = quote_identifier(ac["column_name"], d)
                lines.append(f"ALTER TABLE {tbl_q} DROP COLUMN {col_q};")
            lines.append("")

        # Reverse added tables
        added_tables = diff_result.get("added_tables", [])
        if added_tables:
            lines.append("-- [Rollback 4] Drop newly created tables")
            for at in reversed(added_tables):
                tbl_q = quote_identifier(at["table_name"], d)
                lines.append(f"DROP TABLE IF EXISTS {tbl_q};")
            lines.append("")

        # Restore deleted tables (structure only!)
        deleted_tables = diff_result.get("deleted_tables", [])
        if deleted_tables:
            lines.append("-- [Rollback 5] Recreate dropped tables (STRUCTURE ONLY — restore rows from backup)")
            for dt in deleted_tables:
                full_tbl = base_tables.get(dt["table_name"], dt)
                lines.append(f"-- WARNING: Historical rows of '{dt['table_name']}' must be restored from backup.")
                lines.append(self.migration_generator._render_create_table(full_tbl, d))
                lines.append("")

        # Restore deleted columns (definition only!)
        deleted_cols = diff_result.get("deleted_columns", [])
        if deleted_cols:
            lines.append("-- [Rollback 6] Re-add dropped columns (STRUCTURE ONLY — restore values from backup)")
            for dc in deleted_cols:
                tbl_q = quote_identifier(dc["table_name"], d)
                col_q = quote_identifier(dc["column_name"], d)
                col_def = dc.get("column_def", {})
                default_sql = f" DEFAULT {col_def['default_value']}" if col_def.get("default_value") is not None else ""
                lines.append(f"-- WARNING: Re-adding '{dc['table_name']}.{dc['column_name']}' will NOT restore deleted data.")
                lines.append(f"ALTER TABLE {tbl_q} ADD COLUMN {col_q} {dc['raw_type']}{default_sql};")
            lines.append("")

        # Revert modified columns
        mod_cols = diff_result.get("modified_columns", [])
        if mod_cols:
            lines.append("-- [Rollback 7] Revert modified column definitions")
            for mc in mod_cols:
                inverted = dict(
                    mc,
                    old_col=mc["new_col"],
                    new_col=mc["old_col"],
                    old_type=mc["new_type"],
                    new_type=mc["old_type"],
                    is_data_loss=False,
                )
                lines.extend(self.migration_generator._render_modify_column(inverted, d))
            lines.append("")

        # Restore removed constraints
        removed_cons = [c for c in diff_result.get("constraint_changes", []) if c["change_type"] == "REMOVED"]
        if removed_cons:
            lines.append("-- [Rollback 8] Re-apply removed constraints")
            for con in removed_cons:
                lines.extend(self.migration_generator._render_add_constraint(con, d))
            lines.append("")

        # Restore removed indexes
        removed_idxs = [i for i in diff_result.get("index_changes", []) if i["change_type"] == "REMOVED"]
        if removed_idxs:
            lines.append("-- [Rollback 9] Recreate removed indexes")
            for idx in removed_idxs:
                uniq = "UNIQUE " if idx.get("is_unique") else ""
                idx_q = quote_identifier(idx["index_name"], d)
                tbl_q = quote_identifier(idx["table_name"], d)
                cols_q = ", ".join(quote_identifier(c, d) for c in idx.get("columns", []))
                lines.append(f"CREATE {uniq}INDEX {idx_q} ON {tbl_q} ({cols_q});")
            lines.append("")

        return {
            "rollback_sql": "\n".join(lines).rstrip() + "\n",
            "analysis": analysis,
        }
