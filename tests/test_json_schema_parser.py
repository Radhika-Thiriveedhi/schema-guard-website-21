"""Tests for JSONSchemaParser and CSVSchemaParser."""
import json
from pathlib import Path
from parser.csv_schema_parser import CSVSchemaParser
from parser.json_schema_parser import JSONSchemaParser


def test_parse_ecommerce_json_sample():
    sample = Path(__file__).resolve().parent.parent / "sample_data" / "version_1" / "ecommerce.json"
    parsed = JSONSchemaParser().parse(sample.read_text(encoding="utf-8"))
    assert "customers" in parsed["tables"]
    assert "orders" in parsed["tables"]
    assert parsed["tables"]["orders"]["foreign_keys"][0]["references_table"] == "customers"


def test_parse_array_format_json():
    payload = json.dumps({
        "tables": [
            {"name": "users", "columns": [{"name": "id", "type": "INTEGER", "primary_key": True}]}
        ]
    })
    parsed = JSONSchemaParser().parse(payload)
    assert "users" in parsed["tables"]
    assert parsed["tables"]["users"]["columns"][0]["is_primary_key"] is True


def test_parse_csv_sample():
    sample = Path(__file__).resolve().parent.parent / "sample_data" / "sample_schema.csv"
    parsed = CSVSchemaParser().parse(sample.read_text(encoding="utf-8"))
    assert set(parsed["tables"].keys()) == {"organizations", "users", "api_keys"}
    assert parsed["tables"]["users"]["foreign_keys"][0]["references_table"] == "organizations"
