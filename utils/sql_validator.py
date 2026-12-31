"""Static SQL syntax and safety validation (never executes uploaded SQL)."""
from __future__ import annotations

from typing import Any

import sqlglot
from sqlglot import exp

from utils.constants import DANGEROUS_SQL_STATEMENTS


def validate_sql_schema(sql_text: str, dialect: str = "postgres") -> dict[str, Any]:
    """Validate SQL schema text using SQLGlot without executing any statements."""
    warnings: list[str] = []
    errors: list[str] = []
    upper_text = (sql_text or "").upper()

    for banned in DANGEROUS_SQL_STATEMENTS:
        if banned in upper_text:
            warnings.append(
                f"Detected non-DDL or potentially destructive statement '{banned.strip()}'; "
                "SchemaGuard analyzes DDL only and never executes uploaded SQL."
            )

    read_dialect = None if dialect == "generic" else dialect
    try:
        statements = sqlglot.parse(sql_text, read=read_dialect)
    except sqlglot.errors.ParseError as exc:
        errors.append(f"SQL syntax error ({dialect}): {exc}")
        return {
            "is_valid": False,
            "statement_count": 0,
            "create_table_count": 0,
            "errors": errors,
            "warnings": warnings,
        }

    non_empty = [stmt for stmt in statements if stmt is not None]
    create_tables = [
        stmt for stmt in non_empty
        if isinstance(stmt, exp.Create) and str(stmt.args.get("kind", "")).upper() == "TABLE"
    ]
    if not non_empty:
        errors.append("No SQL statements were found in the input.")
    elif not create_tables:
        warnings.append("No CREATE TABLE statements detected; verify input contains table DDL.")

    return {
        "is_valid": len(errors) == 0,
        "statement_count": len(non_empty),
        "create_table_count": len(create_tables),
        "errors": errors,
        "warnings": warnings,
    }
