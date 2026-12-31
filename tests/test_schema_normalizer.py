"""Tests for SchemaNormalizer and ParserFactory (including SQLite DB inspection)."""
import sqlite3
from pathlib import Path
from parser.parser_factory import ParserFactory


def test_normalizer_detects_orphaned_fk():
    sql = """
    CREATE TABLE orders (
        order_id INTEGER PRIMARY KEY,
        customer_id INTEGER,
        FOREIGN KEY (customer_id) REFERENCES missing_customers(customer_id)
    );
    """
    norm = ParserFactory().parse_and_normalize(sql, source_format="sql", dialect="sqlite")
    assert norm["metadata"]["relationship_count"] == 1
    assert norm["relationships"][0]["is_orphaned"] is True
    assert any("missing table" in w.lower() for w in norm["parse_warnings"])


def test_sqlite_database_inspector(tmp_path: Path):
    db_file = tmp_path / "sample.sqlite"
    conn = sqlite3.connect(str(db_file))
    conn.execute("CREATE TABLE teams (id INTEGER PRIMARY KEY, name TEXT NOT NULL);")
    conn.execute("CREATE TABLE users (id INTEGER PRIMARY KEY, team_id INTEGER REFERENCES teams(id));")
    conn.commit()
    conn.close()

    norm, exported = ParserFactory().inspect_database_and_normalize(db_file)
    assert "teams" in norm["tables"]
    assert "users" in norm["tables"]
    assert len(norm["relationships"]) == 1
    assert "teams" in exported
