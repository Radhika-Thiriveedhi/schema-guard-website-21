"""Tests for TableAnalyzer and PrimaryKeyAnalyzer."""
from analyzer.primary_key_analyzer import PrimaryKeyAnalyzer
from analyzer.table_analyzer import TableAnalyzer
from parser.parser_factory import ParserFactory


def test_table_analyzer_flags_missing_pk():
    sql = """
    CREATE TABLE events (event_name VARCHAR(80), payload TEXT);
    CREATE TABLE users (user_id INTEGER PRIMARY KEY, email VARCHAR(120));
    """
    norm = ParserFactory().parse_and_normalize(sql, "sql", "postgres")
    tables = TableAnalyzer().analyze_tables(norm)
    by_name = {t["table_name"]: t for t in tables}
    assert by_name["events"]["has_primary_key"] is False
    assert len(by_name["events"]["issues"]) == 1
    assert by_name["users"]["has_primary_key"] is True

    pk_summary = PrimaryKeyAnalyzer().analyze(norm)
    assert pk_summary["tables_without_pk"] == ["events"]
