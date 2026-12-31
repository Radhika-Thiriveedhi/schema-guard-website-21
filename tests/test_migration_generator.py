"""Tests for MigrationGenerator, RollbackGenerator, and GeneratedMigrationValidator."""
from comparator.comparison_engine import ComparisonEngine
from migration.migration_preview import MigrationPreview
from parser.parser_factory import ParserFactory


def test_migration_and_rollback_generation():
    v1 = "CREATE TABLE customers (customer_id INTEGER PRIMARY KEY, email VARCHAR(150));"
    v2 = """
    CREATE TABLE customers (customer_id INTEGER PRIMARY KEY);
    CREATE TABLE audit_events (event_id INTEGER PRIMARY KEY, body TEXT);
    """
    factory = ParserFactory()
    n1 = factory.parse_and_normalize(v1, "sql", "postgres")
    n2 = factory.parse_and_normalize(v2, "sql", "postgres")
    diff = ComparisonEngine().run_comparison(n1, n2)

    preview = MigrationPreview().build_preview(n1, n2, diff, dialect="postgres")
    assert "CREATE TABLE audit_events" in preview["forward_sql"]
    assert "ALTER TABLE customers DROP COLUMN email" in preview["forward_sql"]
    assert preview["validation"]["is_valid"] is True
    assert preview["rollback_analysis"]["feasibility"] == "NON_REVERSIBLE_WITHOUT_BACKUP"
    assert "DROP TABLE IF EXISTS audit_events" in preview["rollback_sql"]
