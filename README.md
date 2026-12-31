# SchemaGuard — Database Schema Change Risk Analyzer

SchemaGuard is a Python and Flask engineering platform that compares database schema revisions, analyzes foreign key dependencies, detects potentially breaking or data-loss changes, and generates preview-only migration and rollback SQL scripts before changes are applied.

## Core Capabilities

- **Multi-Format Schema Ingestion**: Parse `.sql` DDL (via SQLGlot across PostgreSQL, SQLite, MySQL, T-SQL, ANSI SQL), `.json` schema definitions, `.csv` tabular schemas (via Pandas), and read-only SQLite `.db` database inspection (via SQLAlchemy Inspector). Uploaded SQL is analyzed statically and never executed against SchemaGuard's database.
- **Schema Comparison Engine**: Detects added/deleted tables, added/deleted columns, data type widening vs. narrowing vs. incompatible conversions, nullability tightening, default changes, constraint updates, and index changes.
- **Relationship & Dependency Topology**: Interactive Cytoscape.js ER and migration-impact graphs, topological creation/drop ordering, orphaned foreign key detection, and per-table downstream blast radius.
- **Migration Risk Detection & Scoring**: Evaluates breaking changes, data-loss risks, backward query compatibility, dialect-specific caveats, pre-migration safety checklist, and prioritized remediation recommendations (Expand/Contract, shadow columns, 3-step nullability rollout).
- **Preview-Only SQL & ReportLab PDFs**: Generates dialect-specific proposed migration SQL, rollback feasibility assessments, Markdown runbooks, Pandas CSV/JSON exports, and formatted PDF risk audit reports.

## Project Structure

```
SchemaGuard/
├── app.py                  # Flask application factory & entrypoint
├── config.py               # Environment & safety limits configuration
├── database/               # SQLite schema & connection helpers
├── models/                 # SQLite persistence models (12 tables)
├── services/               # Business orchestration & ReportLab PDF export
├── parser/                 # SQLGlot, JSON, CSV, SQLAlchemy DB parsers & normalizer
├── analyzer/               # Table, column, constraint, FK, index & dependency analyzers
├── comparator/             # Structural diff detectors & Pandas comparison matrices
├── risk_engine/            # Breaking change, data loss, compatibility & scoring engine
├── migration/              # Dependency-ordered SQL & rollback preview generators
├── graph/                  # Cytoscape.js graph builders, serializers & DOT exporters
├── recommendations/        # Zero-downtime migration & data-safety advisor
├── routes/                 # Flask blueprints & JSON APIs
├── templates/              # Jinja2 templates
├── static/                 # Warm-stone & forest-emerald UI CSS/JS assets
├── sample_data/            # E-Commerce v1, v2, v3 & CSV sample schemas
└── tests/                  # Pytest unit & integration test suite
```

## Quick Start

```bash
cd SchemaGuard
pip install -r requirements.txt
python app.py
```

Open `http://127.0.0.1:5000` in your browser. On first launch, SchemaGuard automatically initializes `instance/schemaguard.db` and seeds sample E-Commerce (v1.0 → v2.0 → v3.0) and CSV Auth projects for immediate exploration.

## Running Tests

```bash
cd SchemaGuard
pytest -v
```
