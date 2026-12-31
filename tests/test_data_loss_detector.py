"""Tests for DataLossDetector."""
from comparator.comparison_engine import ComparisonEngine
from parser.parser_factory import ParserFactory
from risk_engine.data_loss_detector import DataLossDetector


def test_data_loss_detects_table_drop_column_drop_and_narrowing():
    v1 = """
    CREATE TABLE legacy_logs (id INT PRIMARY KEY);
    CREATE TABLE items (id INT PRIMARY KEY, sku VARCHAR(100), legacy_note TEXT);
    """
    v2 = """
    CREATE TABLE items (id INT PRIMARY KEY, sku VARCHAR(20));
    """
    factory = ParserFactory()
    diff = ComparisonEngine().run_comparison(
        factory.parse_and_normalize(v1, "sql", "postgres"),
        factory.parse_and_normalize(v2, "sql", "postgres"),
    )
    risks = DataLossDetector().detect(diff)
    risk_types = {r["risk_type"] for r in risks}
    assert "TABLE_DROP" in risk_types
    assert "COLUMN_DROP" in risk_types
    assert "TYPE_NARROWING" in risk_types
