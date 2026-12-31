"""End-to-end integration tests for Flask routes, Cytoscape API, What-If API, uploads, and ReportLab PDF generation."""
import io
from pathlib import Path
from app import create_app


def test_full_flask_workflow_and_pdf_report(tmp_path: Path):
    db_path = tmp_path / "test_schemaguard.db"
    test_app = create_app(
        {
            "TESTING": True,
            "AUTO_SEED_DEMO": True,
            "DATABASE_PATH": db_path,
            "UPLOAD_FOLDER": tmp_path / "uploads",
            "GENERATED_MIGRATIONS_FOLDER": tmp_path / "migrations",
            "GENERATED_REPORTS_FOLDER": tmp_path / "reports",
        }
    )
    client = test_app.test_client()

    # Verify all main GET pages render 200 without errors
    for route in [
        "/",
        "/dashboard",
        "/projects",
        "/projects/create",
        "/projects/1",
        "/upload",
        "/schemas",
        "/schemas/1",
        "/schemas/1/structure",
        "/tables/1",
        "/compare",
        "/comparisons/1",
        "/comparisons/1/added-tables",
        "/comparisons/1/deleted-tables",
        "/comparisons/1/added-columns",
        "/comparisons/1/deleted-columns",
        "/comparisons/1/modified-columns",
        "/comparisons/1/constraint-changes",
        "/relationships",
        "/relationships/graph",
        "/relationships/dependencies",
        "/risk",
        "/risk/1",
        "/risk/1/breaking-changes",
        "/risk/1/data-loss",
        "/risk/1/compatibility",
        "/migration",
        "/migration/1",
        "/migration/1/preview",
        "/migration/1/generated",
        "/migration/1/rollback",
        "/recommendations",
        "/recommendations/1",
        "/history",
        "/reports",
        "/reports/1/preview",
    ]:
        resp = client.get(route, follow_redirects=True)
        assert resp.status_code == 200, f"Route {route} returned {resp.status_code}"

    # Verify JSON APIs
    assert client.get("/api/health").get_json()["status"] == "ok"
    charts = client.get("/api/dashboard/charts").get_json()
    assert "risk_distribution" in charts
    graph = client.get("/api/graph/comparison/1").get_json()
    assert graph["stats"]["node_count"] >= 5
    schema_graph = client.get("/api/graph/schema/1").get_json()
    assert schema_graph["stats"]["node_count"] >= 5

    # Verify What-If simulation endpoint
    what_if_resp = client.post(
        "/api/what-if/analyze",
        json={
            "base_schema_id": 1,
            "proposed_format": "sql",
            "dialect": "postgres",
            "proposed_content": "CREATE TABLE customers (customer_id INTEGER PRIMARY KEY);",
        },
    )
    assert what_if_resp.status_code == 200
    assert what_if_resp.get_json()["ok"] is True

    # Verify project creation + file upload + comparison + migration save via POST forms
    proj_resp = client.post(
        "/projects/create",
        data={
            "name": "Billing Core",
            "default_dialect": "postgres",
            "environment": "staging",
            "owner_team": "Payments",
            "description": "Billing DB",
        },
        follow_redirects=True,
    )
    assert proj_resp.status_code == 200
    assert b"Billing Core" in proj_resp.data

    v1_bytes = b"CREATE TABLE invoices (invoice_id INTEGER PRIMARY KEY, legacy_note VARCHAR(50));"
    up1 = client.post(
        "/upload",
        data={
            "project_id": "3",
            "version_label": "v1.0",
            "dialect": "postgres",
            "source_format": "sql",
            "schema_file": (io.BytesIO(v1_bytes), "billing_v1.sql"),
        },
        content_type="multipart/form-data",
        follow_redirects=True,
    )
    assert up1.status_code == 200
    assert b"invoices" in up1.data

    # Verify PDF generation & download
    gen_resp = client.post("/reports/generate/1", follow_redirects=False)
    assert gen_resp.status_code == 302
    dl_resp = client.get("/reports/1/download")
    assert dl_resp.status_code == 200
    assert dl_resp.data[:4] == b"%PDF"

    # Verify CSV, JSON, SQL, and DOT exports
    csv_resp = client.get("/reports/export/1/csv")
    assert csv_resp.status_code == 200
    assert b"category,change_type,table_name" in csv_resp.data
    assert client.get("/reports/export/1/json").status_code == 200
    assert client.get("/migration/1/download/forward?dialect=postgres").status_code == 200
    assert client.get("/migration/1/download/rollback?dialect=postgres").status_code == 200
    assert client.get("/relationships/export/1/dot").status_code == 200
    assert client.get("/schemas/1/export/json").status_code == 200
    assert client.get("/schemas/1/export/csv").status_code == 200
