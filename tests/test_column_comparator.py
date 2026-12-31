"""Tests for ColumnComparator and ConstraintComparator."""
from comparator.column_comparator import ColumnComparator
from comparator.constraint_comparator import ConstraintComparator
from parser.parser_factory import ParserFactory


def test_column_and_constraint_comparator():
    s1 = """
    CREATE TABLE orders (
        order_id INTEGER PRIMARY KEY,
        customer_id INTEGER NOT NULL,
        notes TEXT,
        CONSTRAINT fk_cust FOREIGN KEY (customer_id) REFERENCES customers(customer_id)
    );
    """
    s2 = """
    CREATE TABLE orders (
        order_id INTEGER PRIMARY KEY,
        customer_id VARCHAR(100) NOT NULL,
        promo_code VARCHAR(20) NOT NULL
    );
    """
    factory = ParserFactory()
    t1 = factory.parse_and_normalize(s1, "sql", "postgres")["tables"]["orders"]
    t2 = factory.parse_and_normalize(s2, "sql", "postgres")["tables"]["orders"]

    col_diff = ColumnComparator().compare_table_columns("orders", t1, t2)
    assert col_diff["added_columns"][0]["unsafe_not_null"] is True
    assert col_diff["deleted_columns"][0]["column_name"] == "notes"
    assert col_diff["modified_columns"][0]["column_name"] == "customer_id"

    con_diff = ConstraintComparator().compare_table_constraints("orders", t1, t2)
    assert any(c["constraint_type"] == "FOREIGN KEY" and c["change_type"] == "REMOVED" for c in con_diff)
