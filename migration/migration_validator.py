"""Validates generated SQL migration scripts using SQLGlot without executing them."""
from __future__ import annotations

from typing import Any

import sqlglot


class GeneratedMigrationValidator:
    """Syntax and safety validator for generated SQL migration previews."""

    def validate(self, sql_script: str, dialect: str = "postgres") -> dict[str, Any]:
        """Parse generated SQL statements using SQLGlot to confirm syntactic validity."""
        notes: list[str] = []
        executable_lines = [
            line for line in (sql_script or "").splitlines()
            if line.strip() and not line.strip().startswith("--")
        ]
        cleaned_sql = "\n".join(executable_lines).strip()

        if not cleaned_sql:
            notes.append("No executable DDL statements emitted (comment-only advisory script or no changes).")
            return {"is_valid": True, "statement_count": 0, "notes": notes}

        read_dialect = None if dialect == "generic" else dialect
        try:
            stmts = sqlglot.parse(cleaned_sql, read=read_dialect)
            stmt_count = len([s for s in stmts if s is not None])
            notes.append(f"Validated {stmt_count} generated DDL statement(s) against {dialect.upper()} grammar.")
            return {"is_valid": True, "statement_count": stmt_count, "notes": notes}
        except sqlglot.errors.ParseError as exc:
            notes.append(f"Syntax verification warning for {dialect.upper()}: {exc}")
            return {"is_valid": False, "statement_count": 0, "notes": notes}
