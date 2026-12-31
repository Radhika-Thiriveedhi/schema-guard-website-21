"""Tests for ColumnAnalyzer and DataTypeAnalyzer."""
from analyzer.column_analyzer import ColumnAnalyzer
from analyzer.data_type_analyzer import DataTypeAnalyzer
from parser.parser_factory import ParserFactory


def test_column_and_data_type_transitions():
    sql_v1 = "CREATE TABLE t (id INTEGER PRIMARY KEY, code VARCHAR(50), amount DECIMAL(12,2), ref INT);"
    sql_v2 = "CREATE TABLE t (id INTEGER PRIMARY KEY, code VARCHAR(20), amount DECIMAL(14,2), ref VARCHAR(50));"
    factory = ParserFactory()
    n1 = factory.parse_and_normalize(sql_v1, "sql", "postgres")
    n2 = factory.parse_and_normalize(sql_v2, "sql", "postgres")

    cols_v1 = {c["name"]: c for c in n1["tables"]["t"]["columns"]}
    cols_v2 = {c["name"]: c for c in n2["tables"]["t"]["columns"]}

    dta = DataTypeAnalyzer()
    assert dta.classify_type_transition(cols_v1["code"], cols_v2["code"])["status"] == "NARROWING"
    assert dta.classify_type_transition(cols_v1["amount"], cols_v2["amount"])["status"] == "WIDENING"
    assert dta.classify_type_transition(cols_v1["ref"], cols_v2["ref"])["status"] == "COERCIBLE_TYPE_CHANGE"

    summary = ColumnAnalyzer().analyze_schema_columns(n1)
    assert summary["total_columns"] == 4
