"""Tests for SQLSchemaParser powered by SQLGlot."""
import pytest
from parser.sql_parser import SQLSchemaParser


def test_parse_create_tables_and_constraints():
    sql = """
    CREATE TABLE customers (
        customer_id INTEGER PRIMARY KEY,
        customer_name VARCHAR(100) NOT NULL,
        email VARCHAR(150) UNIQUE
    );
    CREATE TABLE orders (
        order_id INTEGER PRIMARY KEY,
        customer_id INTEGER NOT NULL,
        total_amount DECIMAL(10,2) CHECK (total_amount >= 0),
        CONSTRAINT fk_orders_customer FOREIGN KEY (customer_id) REFERENCES customers(customer_id) ON DELETE CASCADE
    );
    CREATE INDEX idx_orders_cust ON orders(customer_id);
    """
    parsed = SQLSchemaParser().parse(sql, dialect="postgres")
    assert set(parsed["tables"].keys()) == {"customers", "orders"}
    assert parsed["tables"]["customers"]["primary_key"] == ["customer_id"]
    assert len(parsed["tables"]["orders"]["foreign_keys"]) == 1
    assert parsed["tables"]["orders"]["foreign_keys"][0]["on_delete"] == "CASCADE"
    assert len(parsed["tables"]["orders"]["indexes"]) == 1


def test_invalid_sql_raises_value_error():
    with pytest.raises(ValueError):
        SQLSchemaParser().parse("CREATE TABLE broken (id INT", dialect="postgres")
