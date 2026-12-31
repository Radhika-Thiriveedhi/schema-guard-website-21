"""Tests for BreakingChangeDetector and CompatibilityChecker."""
from comparator.comparison_engine import ComparisonEngine
from parser.parser_factory import ParserFactory
from risk_engine.breaking_change_detector import BreakingChangeDetector
from risk_engine.compatibility_checker import CompatibilityChecker


def test_breaking_change_and_compatibility():
    v1 = "CREATE TABLE customers (id INTEGER PRIMARY KEY, email VARCHAR(150));"
    v2 = "CREATE TABLE customers (id INTEGER PRIMARY KEY, phone VARCHAR(20) NOT NULL);"
    factory = ParserFactory()
    n1 = factory.parse_and_normalize(v1, "sql", "sqlite")
    n2 = factory.parse_and_normalize(v2, "sql", "sqlite")

    diff = ComparisonEngine().run_comparison(n1, n2)
    breaking = BreakingChangeDetector().detect(diff)
    compat = CompatibilityChecker().check(diff, dialect="sqlite")

    cats = {b["category"] for b in breaking}
    assert "DELETED_COLUMN" in cats
    assert "ADDED_NOT_NULL_NO_DEFAULT" in cats
    assert compat["backward_compatible"] is False
    assert any(n["dialect"] == "sqlite" for n in compat["dialect_notes"])
