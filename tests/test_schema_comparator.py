"""Tests for SchemaComparator and ComparisonEngine."""
from pathlib import Path
from comparator.comparison_engine import ComparisonEngine
from parser.parser_factory import ParserFactory


def test_ecommerce_v1_to_v2_diff():
    base_dir = Path(__file__).resolve().parent.parent / "sample_data"
    v1_sql = (base_dir / "version_1" / "ecommerce.sql").read_text(encoding="utf-8")
    v2_sql = (base_dir / "version_2" / "ecommerce.sql").read_text(encoding="utf-8")

    factory = ParserFactory()
    n1 = factory.parse_and_normalize(v1_sql, "sql", "postgres")
    n2 = factory.parse_and_normalize(v2_sql, "sql", "postgres")

    diff = ComparisonEngine().run_comparison(n1, n2)
    assert [t["table_name"] for t in diff["added_tables"]] == ["shipping_addresses"]
    assert [c["column_name"] for c in diff["deleted_columns"]] == ["email"]
    mod_names = {(m["table_name"], m["column_name"]) for m in diff["modified_columns"]}
    assert ("orders", "customer_id") in mod_names
    assert ("products", "price") in mod_names
    assert len(diff["table_matrix"]) >= 4
