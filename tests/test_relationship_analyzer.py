"""Tests for RelationshipAnalyzer and DependencyAnalyzer."""
from analyzer.dependency_analyzer import DependencyAnalyzer
from analyzer.relationship_analyzer import RelationshipAnalyzer
from parser.parser_factory import ParserFactory


def test_dependency_order_and_blast_radius():
    sql = """
    CREATE TABLE users (id INTEGER PRIMARY KEY);
    CREATE TABLE orders (id INTEGER PRIMARY KEY, user_id INTEGER REFERENCES users(id));
    CREATE TABLE payments (id INTEGER PRIMARY KEY, order_id INTEGER REFERENCES orders(id) ON DELETE CASCADE);
    """
    norm = ParserFactory().parse_and_normalize(sql, "sql", "postgres")
    rel_res = RelationshipAnalyzer().analyze(norm)
    dep_res = DependencyAnalyzer().analyze(norm)

    assert rel_res["total_relationships"] == 2
    assert len(rel_res["cascade_delete_edges"]) == 1
    assert dep_res["creation_order"] == ["users", "orders", "payments"]
    assert dep_res["drop_order"] == ["payments", "orders", "users"]
    assert dep_res["blast_radius"]["users"] == ["orders", "payments"]
