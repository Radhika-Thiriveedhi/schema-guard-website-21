"""SQLite database connection and initialization helpers for SchemaGuard."""
from __future__ import annotations

import sqlite3
from pathlib import Path
from typing import Any, Iterable, Optional

from flask import current_app, g, has_app_context

from config import Config

SCHEMA_SQL_PATH = Path(__file__).resolve().parent / "schema.sql"


def get_db_path() -> Path:
    """Resolve the active SQLite database path from Flask config or default Config."""
    if has_app_context():
        db_path = current_app.config.get("DATABASE_PATH", Config.DATABASE_PATH)
        return Path(db_path)
    return Path(Config.DATABASE_PATH)


def create_connection(db_path: Optional[Path] = None) -> sqlite3.Connection:
    """Open a configured SQLite connection with foreign keys and Row factory."""
    target_path = Path(db_path) if db_path else get_db_path()
    target_path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(target_path), detect_types=sqlite3.PARSE_DECLTYPES)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON;")
    return conn


def get_db() -> sqlite3.Connection:
    """Return a request-scoped SQLite connection when inside an app context."""
    if has_app_context():
        if "db" not in g:
            g.db = create_connection()
        return g.db
    return create_connection()


def close_db(exception: Optional[BaseException] = None) -> None:
    """Close the request-scoped SQLite connection if open."""
    db = g.pop("db", None) if has_app_context() else None
    if db is not None:
        db.close()


def init_db(db_path: Optional[Path] = None) -> None:
    """Initialize all application tables using database/schema.sql."""
    conn = create_connection(db_path)
    try:
        sql_script = SCHEMA_SQL_PATH.read_text(encoding="utf-8")
        conn.executescript(sql_script)
        conn.commit()
    finally:
        conn.close()


def query_all(
    sql: str,
    params: Iterable[Any] = (),
    db: Optional[sqlite3.Connection] = None,
) -> list[dict[str, Any]]:
    """Execute a SELECT query and return rows as plain dictionaries."""
    own_conn = db is None and not has_app_context()
    conn = db or get_db()
    try:
        cursor = conn.execute(sql, tuple(params))
        return [dict(row) for row in cursor.fetchall()]
    finally:
        if own_conn:
            conn.close()


def query_one(
    sql: str,
    params: Iterable[Any] = (),
    db: Optional[sqlite3.Connection] = None,
) -> Optional[dict[str, Any]]:
    """Execute a SELECT query and return the first row as a dictionary or None."""
    own_conn = db is None and not has_app_context()
    conn = db or get_db()
    try:
        cursor = conn.execute(sql, tuple(params))
        row = cursor.fetchone()
        return dict(row) if row is not None else None
    finally:
        if own_conn:
            conn.close()


def execute_query(
    sql: str,
    params: Iterable[Any] = (),
    db: Optional[sqlite3.Connection] = None,
    commit: bool = True,
) -> int:
    """Execute an INSERT/UPDATE/DELETE statement and return lastrowid."""
    own_conn = db is None and not has_app_context()
    conn = db or get_db()
    try:
        cursor = conn.execute(sql, tuple(params))
        if commit:
            conn.commit()
        return int(cursor.lastrowid or 0)
    finally:
        if own_conn:
            conn.close()
