"""CREATE TABLE, CREATE INDEX, and ALTER TABLE AST parsing helpers."""
from __future__ import annotations

from typing import Any

from sqlglot import exp

from parser.column_parser import parse_sqlglot_column_def
from parser.constraint_parser import parse_table_constraint_node, synthesize_column_constraints
from utils.schema_helpers import normalize_identifier


def parse_create_table_statement(stmt: exp.Create, dialect: str = "postgres") -> dict[str, Any] | None:
    """Parse a SQLGlot CREATE TABLE AST node into an intermediate table definition."""
    schema_node = stmt.this
    if isinstance(schema_node, exp.Table):
        table_name = normalize_identifier(schema_node.name)
        return {
            "name": table_name,
            "comment": "",
            "columns": [],
            "constraints": [],
            "indexes": [],
            "foreign_keys": [],
            "primary_key": [],
        }

    if not isinstance(schema_node, exp.Schema) or not isinstance(schema_node.this, exp.Table):
        return None

    table_name = normalize_identifier(schema_node.this.name)
    columns: list[dict[str, Any]] = []
    constraints: list[dict[str, Any]] = []
    foreign_keys: list[dict[str, Any]] = []

    ordinal = 1
    for expr in schema_node.expressions or []:
        if isinstance(expr, exp.ColumnDef):
            col_dict = parse_sqlglot_column_def(expr, ordinal_position=ordinal, dialect=dialect)
            inline_fk = col_dict.pop("inline_fk", None)
            columns.append(col_dict)
            if inline_fk:
                inline_fk["name"] = f"fk_{table_name}_{col_dict['name']}_{inline_fk['references_table']}"
                foreign_keys.append(inline_fk)
                constraints.append(
                    {
                        "name": inline_fk["name"],
                        "type": "FOREIGN KEY",
                        "columns": inline_fk["columns"],
                        "references_table": inline_fk["references_table"],
                        "references_columns": inline_fk["references_columns"],
                        "on_delete": inline_fk["on_delete"],
                        "on_update": inline_fk["on_update"],
                        "expression": None,
                    }
                )
            ordinal += 1
        else:
            constraint_dict, fk_dict = parse_table_constraint_node(expr, table_name, dialect=dialect)
            if constraint_dict:
                constraints.append(constraint_dict)
            if fk_dict:
                foreign_keys.append(fk_dict)

    # Propagate table-level PRIMARY KEY / UNIQUE back onto column flags
    pk_cols: list[str] = []
    unique_single_cols: set[str] = set()
    for c in constraints:
        if c["type"] == "PRIMARY KEY":
            for col_name in c["columns"]:
                if col_name not in pk_cols:
                    pk_cols.append(col_name)
        elif c["type"] == "UNIQUE" and len(c["columns"]) == 1:
            unique_single_cols.add(c["columns"][0])

    for col in columns:
        if col["name"] in pk_cols:
            col["is_primary_key"] = True
            col["nullable"] = False
            col["is_unique"] = True
        elif col.get("is_primary_key") and col["name"] not in pk_cols:
            pk_cols.append(col["name"])
        if col["name"] in unique_single_cols:
            col["is_unique"] = True

    constraints = synthesize_column_constraints(table_name, columns, constraints)

    return {
        "name": table_name,
        "comment": "",
        "columns": columns,
        "constraints": constraints,
        "indexes": [],
        "foreign_keys": foreign_keys,
        "primary_key": pk_cols,
    }


def parse_create_index_statement(stmt: exp.Create) -> tuple[str, dict[str, Any]] | None:
    """Extract table name and index metadata from a CREATE INDEX statement."""
    idx_node = stmt.this
    if not isinstance(idx_node, exp.Index):
        return None
    table_node = idx_node.args.get("table")
    if not isinstance(table_node, exp.Table):
        return None
    table_name = normalize_identifier(table_node.name)
    idx_name = normalize_identifier(idx_node.name) or f"idx_{table_name}"
    params = idx_node.args.get("params")
    idx_cols: list[str] = []
    if isinstance(params, exp.IndexParameters):
        for col_expr in params.args.get("columns") or []:
            if isinstance(col_expr, exp.Ordered) and isinstance(col_expr.this, exp.Column):
                idx_cols.append(normalize_identifier(col_expr.this.name))
            elif hasattr(col_expr, "name"):
                idx_cols.append(normalize_identifier(col_expr.name))
    is_unique = bool(stmt.args.get("unique"))
    return table_name, {
        "name": idx_name,
        "columns": idx_cols,
        "is_unique": is_unique,
        "index_type": "BTREE",
    }


def apply_alter_table_statement(stmt: exp.Alter, tables: dict[str, dict[str, Any]], dialect: str = "postgres") -> None:
    """Apply basic ALTER TABLE ADD COLUMN / ADD CONSTRAINT statements to parsed tables."""
    table_node = stmt.this
    if not isinstance(table_node, exp.Table):
        return
    table_name = normalize_identifier(table_node.name)
    tbl = tables.get(table_name)
    if tbl is None:
        return

    for action in stmt.args.get("actions") or []:
        if isinstance(action, exp.ColumnDef):
            next_pos = len(tbl["columns"]) + 1
            col_dict = parse_sqlglot_column_def(action, ordinal_position=next_pos, dialect=dialect)
            inline_fk = col_dict.pop("inline_fk", None)
            tbl["columns"].append(col_dict)
            if inline_fk:
                tbl["foreign_keys"].append(inline_fk)
                tbl["constraints"].append(
                    {
                        "name": inline_fk["name"],
                        "type": "FOREIGN KEY",
                        "columns": inline_fk["columns"],
                        "references_table": inline_fk["references_table"],
                        "references_columns": inline_fk["references_columns"],
                        "on_delete": inline_fk["on_delete"],
                        "on_update": inline_fk["on_update"],
                        "expression": None,
                    }
                )
        elif isinstance(action, exp.AddConstraint):
            for inner in action.expressions or []:
                c_dict, fk_dict = parse_table_constraint_node(inner, table_name, dialect=dialect)
                if c_dict:
                    tbl["constraints"].append(c_dict)
                if fk_dict:
                    tbl["foreign_keys"].append(fk_dict)
        elif isinstance(action, (exp.Constraint, exp.ForeignKey, exp.UniqueColumnConstraint, exp.PrimaryKey)):
            c_dict, fk_dict = parse_table_constraint_node(action, table_name, dialect=dialect)
            if c_dict:
                tbl["constraints"].append(c_dict)
            if fk_dict:
                tbl["foreign_keys"].append(fk_dict)
