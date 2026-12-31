"""Generates proposed SQL migration scripts (preview-only; never auto-executed)."""
from __future__ import annotations

from typing import Any

from migration.migration_analyzer import MigrationAnalyzer
from utils.security import quote_identifier


class MigrationGenerator:
    """Produces dialect-aware proposed ALTER / CREATE / DROP SQL scripts from schema diffs."""

    def __init__(self) -> None:
        self.analyzer = MigrationAnalyzer()

    def generate(
        self,
        base_schema: dict[str, Any],
        target_schema: dict[str, Any],
        diff_result: dict[str, Any],
        dialect: str = "postgres",
    ) -> str:
        """Build a complete, readable proposed migration script for developer review."""
        plan = self.analyzer.build_execution_plan(base_schema, target_schema, diff_result)
        target_tables = target_schema.get("tables", {})
        d = (dialect or "postgres").lower()

        lines: list[str] = [
            "-- ============================================================================",
            f"-- SchemaGuard Proposed Migration Preview ({d.upper()})",
            f"-- Source: {diff_result.get('base_schema_name', 'base')} -> Target: {diff_result.get('target_schema_name', 'target')}",
            "-- NOTICE: Preview script only. Review locks, backfills, and backups before running.",
            "-- ============================================================================",
            "",
        ]

        if not diff_result.get("change_items"):
            lines.append("-- No structural differences detected. No migration statements required.")
            return "\n".join(lines)

        # 1. Drop removed foreign keys / constraints first
        removed_cons = [c for c in diff_result.get("constraint_changes", []) if c["change_type"] == "REMOVED"]
        if removed_cons:
            lines.append("-- [Phase 1] Drop removed constraints")
            for con in removed_cons:
                tbl_q = quote_identifier(con["table_name"], d)
                cname_q = quote_identifier(con["constraint_name"], d)
                if d == "sqlite":
                    lines.append(
                        f"-- SQLite notice: dropping constraint '{con['constraint_name']}' on {tbl_q} requires table rebuild."
                    )
                elif d == "mysql" and con["constraint_type"] == "FOREIGN KEY":
                    lines.append(f"ALTER TABLE {tbl_q} DROP FOREIGN KEY {cname_q};")
                else:
                    lines.append(f"ALTER TABLE {tbl_q} DROP CONSTRAINT IF EXISTS {cname_q};")
            lines.append("")

        # 2. Drop removed indexes
        removed_idxs = [i for i in diff_result.get("index_changes", []) if i["change_type"] == "REMOVED"]
        if removed_idxs:
            lines.append("-- [Phase 2] Drop removed indexes")
            for idx in removed_idxs:
                idx_q = quote_identifier(idx["index_name"], d)
                tbl_q = quote_identifier(idx["table_name"], d)
                if d == "mysql":
                    lines.append(f"DROP INDEX {idx_q} ON {tbl_q};")
                else:
                    lines.append(f"DROP INDEX IF EXISTS {idx_q};")
            lines.append("")

        # 3. Create added tables
        if plan["ordered_added_tables"]:
            lines.append("-- [Phase 3] Create new tables")
            for tbl_info in plan["ordered_added_tables"]:
                tbl_name = tbl_info["table_name"]
                full_tbl = target_tables.get(tbl_name, tbl_info)
                lines.append(self._render_create_table(full_tbl, d))
                lines.append("")

        # 4. Add new columns
        added_cols = diff_result.get("added_columns", [])
        if added_cols:
            lines.append("-- [Phase 4] Add new columns")
            for ac in added_cols:
                tbl_q = quote_identifier(ac["table_name"], d)
                col_q = quote_identifier(ac["column_name"], d)
                col_def = ac.get("column_def", {})
                null_sql = "" if ac["nullable"] else " NOT NULL"
                default_sql = f" DEFAULT {ac['default_value']}" if ac.get("default_value") is not None else ""
                if ac.get("unsafe_not_null"):
                    lines.append(
                        f"-- WARNING: '{ac['table_name']}.{ac['column_name']}' is NOT NULL without DEFAULT; consider adding NULLABLE first and backfilling."
                    )
                lines.append(f"ALTER TABLE {tbl_q} ADD COLUMN {col_q} {ac['raw_type']}{default_sql}{null_sql};")
                if col_def.get("is_unique"):
                    lines.append(
                        f"ALTER TABLE {tbl_q} ADD CONSTRAINT {quote_identifier('uq_' + ac['table_name'] + '_' + ac['column_name'], d)} UNIQUE ({col_q});"
                    )
            lines.append("")

        # 5. Modify existing columns
        mod_cols = diff_result.get("modified_columns", [])
        if mod_cols:
            lines.append("-- [Phase 5] Modify existing columns")
            for mc in mod_cols:
                lines.extend(self._render_modify_column(mc, d))
            lines.append("")

        # 6. Add new constraints
        added_cons = [c for c in diff_result.get("constraint_changes", []) if c["change_type"] == "ADDED"]
        # Filter out constraints already emitted for brand-new tables or single-col inline uniques
        if added_cons:
            lines.append("-- [Phase 6] Enforce new constraints")
            for con in added_cons:
                lines.extend(self._render_add_constraint(con, d))
            lines.append("")

        # 7. Create added indexes
        added_idxs = [i for i in diff_result.get("index_changes", []) if i["change_type"] == "ADDED"]
        if added_idxs:
            lines.append("-- [Phase 7] Create new indexes")
            for idx in added_idxs:
                uniq = "UNIQUE " if idx.get("is_unique") else ""
                idx_q = quote_identifier(idx["index_name"], d)
                tbl_q = quote_identifier(idx["table_name"], d)
                cols_q = ", ".join(quote_identifier(c, d) for c in idx.get("columns", []))
                lines.append(f"CREATE {uniq}INDEX {idx_q} ON {tbl_q} ({cols_q});")
            lines.append("")

        # 8. Drop deleted columns
        del_cols = diff_result.get("deleted_columns", [])
        if del_cols:
            lines.append("-- [Phase 8] Drop removed columns (DATA LOSS WARNING)")
            for dc in del_cols:
                tbl_q = quote_identifier(dc["table_name"], d)
                col_q = quote_identifier(dc["column_name"], d)
                lines.append(f"-- CAUTION: Dropping '{dc['table_name']}.{dc['column_name']}' permanently removes stored column data.")
                lines.append(f"ALTER TABLE {tbl_q} DROP COLUMN {col_q};")
            lines.append("")

        # 9. Drop deleted tables
        if plan["ordered_deleted_tables"]:
            lines.append("-- [Phase 9] Drop removed tables (CRITICAL DATA LOSS WARNING)")
            for dt in plan["ordered_deleted_tables"]:
                tbl_q = quote_identifier(dt["table_name"], d)
                lines.append(f"-- CAUTION: Verify archival/backup of '{dt['table_name']}' before executing DROP TABLE.")
                lines.append(f"DROP TABLE IF EXISTS {tbl_q};")
            lines.append("")

        return "\n".join(lines).rstrip() + "\n"

    def _render_create_table(self, tbl: dict[str, Any], dialect: str) -> str:
        tbl_q = quote_identifier(tbl["name"], dialect)
        col_lines: list[str] = []
        pk_cols = tbl.get("primary_key", [])

        for col in tbl.get("columns", []):
            col_q = quote_identifier(col["name"], dialect)
            parts = [f"    {col_q} {col['raw_type']}"]
            if len(pk_cols) == 1 and col["name"] == pk_cols[0]:
                parts.append("PRIMARY KEY")
            elif not col.get("nullable", True):
                parts.append("NOT NULL")
            if col.get("default_value") is not None:
                parts.append(f"DEFAULT {col['default_value']}")
            if col.get("check_expression"):
                parts.append(f"CHECK ({col['check_expression']})")
            col_lines.append(" ".join(parts))

        if len(pk_cols) > 1:
            pk_sql = ", ".join(quote_identifier(c, dialect) for c in pk_cols)
            col_lines.append(f"    PRIMARY KEY ({pk_sql})")

        for fk in tbl.get("foreign_keys", []):
            fk_name = quote_identifier(fk["name"], dialect)
            src = ", ".join(quote_identifier(c, dialect) for c in fk.get("columns", []))
            ref_tbl = quote_identifier(fk["references_table"], dialect)
            ref_cols = ", ".join(quote_identifier(c, dialect) for c in fk.get("references_columns", []))
            on_del = f" ON DELETE {fk['on_delete']}" if fk.get("on_delete") and fk["on_delete"] != "NO ACTION" else ""
            col_lines.append(f"    CONSTRAINT {fk_name} FOREIGN KEY ({src}) REFERENCES {ref_tbl} ({ref_cols}){on_del}")

        return f"CREATE TABLE {tbl_q} (\n" + ",\n".join(col_lines) + "\n);"

    def _render_modify_column(self, mc: dict[str, Any], dialect: str) -> list[str]:
        tbl_q = quote_identifier(mc["table_name"], dialect)
        col_q = quote_identifier(mc["column_name"], dialect)
        new_col = mc["new_col"]
        out: list[str] = []

        if mc.get("is_data_loss"):
            out.append(f"-- WARNING: Potential data loss / truncation converting {mc['table_name']}.{mc['column_name']} ({mc['old_type']} -> {mc['new_type']}).")

        if dialect == "sqlite":
            out.append(
                f"-- SQLite requires table rebuild to change {mc['table_name']}.{mc['column_name']} to {mc['new_type']} "
                f"({'NULL' if new_col['nullable'] else 'NOT NULL'})."
            )
            return out

        if dialect == "mysql":
            null_kw = "NULL" if new_col.get("nullable", True) else "NOT NULL"
            def_kw = f" DEFAULT {new_col['default_value']}" if new_col.get("default_value") is not None else ""
            out.append(f"ALTER TABLE {tbl_q} MODIFY COLUMN {col_q} {mc['new_type']} {null_kw}{def_kw};")
            return out

        if dialect == "tsql":
            null_kw = "NULL" if new_col.get("nullable", True) else "NOT NULL"
            out.append(f"ALTER TABLE {tbl_q} ALTER COLUMN {col_q} {mc['new_type']} {null_kw};")
            return out

        # Default PostgreSQL / ANSI
        if mc.get("type_changed"):
            out.append(f"ALTER TABLE {tbl_q} ALTER COLUMN {col_q} TYPE {mc['new_type']};")
        if mc.get("nullability_changed"):
            action = "DROP NOT NULL" if new_col.get("nullable", True) else "SET NOT NULL"
            out.append(f"ALTER TABLE {tbl_q} ALTER COLUMN {col_q} {action};")
        if mc.get("default_changed"):
            if new_col.get("default_value") is not None:
                out.append(f"ALTER TABLE {tbl_q} ALTER COLUMN {col_q} SET DEFAULT {new_col['default_value']};")
            else:
                out.append(f"ALTER TABLE {tbl_q} ALTER COLUMN {col_q} DROP DEFAULT;")
        return out

    def _render_add_constraint(self, con: dict[str, Any], dialect: str) -> list[str]:
        tbl_q = quote_identifier(con["table_name"], dialect)
        cname_q = quote_identifier(con["constraint_name"], dialect)
        cols_q = ", ".join(quote_identifier(c, dialect) for c in con.get("columns", []))
        ctype = con["constraint_type"]

        if dialect == "sqlite":
            return [f"-- SQLite notice: adding {ctype} constraint '{con['constraint_name']}' on {tbl_q} requires table rebuild."]

        if ctype == "FOREIGN KEY":
            ref_tbl = quote_identifier(con.get("references_table") or "", dialect)
            ref_cols = ", ".join(quote_identifier(c, dialect) for c in con.get("references_columns", []))
            on_del = f" ON DELETE {con['on_delete']}" if con.get("on_delete") and con["on_delete"] != "NO ACTION" else ""
            return [f"ALTER TABLE {tbl_q} ADD CONSTRAINT {cname_q} FOREIGN KEY ({cols_q}) REFERENCES {ref_tbl} ({ref_cols}){on_del};"]
        if ctype == "UNIQUE":
            return [f"ALTER TABLE {tbl_q} ADD CONSTRAINT {cname_q} UNIQUE ({cols_q});"]
        if ctype == "PRIMARY KEY":
            return [f"ALTER TABLE {tbl_q} ADD CONSTRAINT {cname_q} PRIMARY KEY ({cols_q});"]
        if ctype == "CHECK" and con.get("expression"):
            return [f"ALTER TABLE {tbl_q} ADD CONSTRAINT {cname_q} CHECK ({con['expression']});"]
        return []
