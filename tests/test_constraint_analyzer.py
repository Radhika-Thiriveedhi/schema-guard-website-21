"""Tests for ConstraintAnalyzer, ForeignKeyAnalyzer, and IndexAnalyzer."""
from analyzer.constraint_analyzer import ConstraintAnalyzer
from analyzer.foreign_key_analyzer import ForeignKeyAnalyzer
from analyzer.index_analyzer import IndexAnalyzer
from parser.parser_factory import ParserFactory


def test_fk_type_mismatch_and_unindexed_fk_detection():
    sql = """
    CREATE TABLE customers (customer_id INTEGER PRIMARY KEY);
    CREATE TABLE orders (
        order_id INTEGER PRIMARY KEY,
        customer_id VARCHAR(50) NOT NULL,
        FOREIGN KEY (customer_id) REFERENCES customers(customer_id)
    );
    """
    norm = ParserFactory().parse_and_normalize(sql, "sql", "postgres")
    fk_res = ForeignKeyAnalyzer().analyze(norm)
    idx_res = IndexAnalyzer().analyze(norm)
    con_res = ConstraintAnalyzer().analyze(norm)

    assert len(fk_res["type_mismatches"]) == 1
    assert len(idx_res["unindexed_foreign_keys"]) == 1
    assert con_res["by_type"]["FOREIGN KEY"] == 1
