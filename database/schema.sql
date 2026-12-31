-- SchemaGuard Application Database Schema (SQLite)
-- Stores project metadata, normalized schema snapshots, comparison diffs,
-- risk assessments, migration previews, reports, and analysis audit trail.

PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS projects (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL UNIQUE,
    slug TEXT NOT NULL UNIQUE,
    description TEXT DEFAULT '',
    default_dialect TEXT NOT NULL DEFAULT 'postgres',
    environment TEXT NOT NULL DEFAULT 'production',
    owner_team TEXT DEFAULT 'Platform Data Engineering',
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS schemas (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    project_id INTEGER NOT NULL,
    version_label TEXT NOT NULL,
    source_format TEXT NOT NULL,
    dialect TEXT NOT NULL DEFAULT 'postgres',
    file_name TEXT DEFAULT '',
    file_path TEXT DEFAULT '',
    raw_content TEXT NOT NULL,
    normalized_json TEXT NOT NULL,
    checksum TEXT NOT NULL,
    table_count INTEGER NOT NULL DEFAULT 0,
    column_count INTEGER NOT NULL DEFAULT 0,
    constraint_count INTEGER NOT NULL DEFAULT 0,
    relationship_count INTEGER NOT NULL DEFAULT 0,
    parse_warnings TEXT DEFAULT '[]',
    notes TEXT DEFAULT '',
    created_at TEXT NOT NULL,
    FOREIGN KEY (project_id) REFERENCES projects(id) ON DELETE CASCADE,
    UNIQUE (project_id, version_label)
);

CREATE TABLE IF NOT EXISTS "tables" (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    schema_id INTEGER NOT NULL,
    table_name TEXT NOT NULL,
    column_count INTEGER NOT NULL DEFAULT 0,
    primary_key_columns TEXT DEFAULT '[]',
    has_primary_key INTEGER NOT NULL DEFAULT 0,
    foreign_key_count INTEGER NOT NULL DEFAULT 0,
    index_count INTEGER NOT NULL DEFAULT 0,
    comment TEXT DEFAULT '',
    created_at TEXT NOT NULL,
    FOREIGN KEY (schema_id) REFERENCES schemas(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS "columns" (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    table_id INTEGER NOT NULL,
    schema_id INTEGER NOT NULL,
    column_name TEXT NOT NULL,
    raw_type TEXT NOT NULL,
    canonical_type TEXT NOT NULL,
    base_type TEXT NOT NULL,
    length INTEGER,
    precision_val INTEGER,
    scale_val INTEGER,
    is_nullable INTEGER NOT NULL DEFAULT 1,
    is_primary_key INTEGER NOT NULL DEFAULT 0,
    is_unique INTEGER NOT NULL DEFAULT 0,
    is_auto_increment INTEGER NOT NULL DEFAULT 0,
    default_value TEXT,
    check_expression TEXT,
    ordinal_position INTEGER NOT NULL DEFAULT 0,
    FOREIGN KEY (table_id) REFERENCES "tables"(id) ON DELETE CASCADE,
    FOREIGN KEY (schema_id) REFERENCES schemas(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS constraints (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    table_id INTEGER NOT NULL,
    schema_id INTEGER NOT NULL,
    constraint_name TEXT NOT NULL,
    constraint_type TEXT NOT NULL,
    columns_json TEXT NOT NULL DEFAULT '[]',
    references_table TEXT,
    references_columns_json TEXT DEFAULT '[]',
    on_delete_action TEXT,
    on_update_action TEXT,
    definition TEXT DEFAULT '',
    FOREIGN KEY (table_id) REFERENCES "tables"(id) ON DELETE CASCADE,
    FOREIGN KEY (schema_id) REFERENCES schemas(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS relationships (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    schema_id INTEGER NOT NULL,
    constraint_name TEXT NOT NULL,
    source_table TEXT NOT NULL,
    source_columns_json TEXT NOT NULL DEFAULT '[]',
    target_table TEXT NOT NULL,
    target_columns_json TEXT NOT NULL DEFAULT '[]',
    cardinality TEXT NOT NULL DEFAULT 'many-to-one',
    on_delete_action TEXT DEFAULT 'NO ACTION',
    on_update_action TEXT DEFAULT 'NO ACTION',
    is_orphaned INTEGER NOT NULL DEFAULT 0,
    FOREIGN KEY (schema_id) REFERENCES schemas(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS comparisons (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    project_id INTEGER NOT NULL,
    base_schema_id INTEGER NOT NULL,
    target_schema_id INTEGER NOT NULL,
    comparison_title TEXT NOT NULL,
    dialect TEXT NOT NULL DEFAULT 'postgres',
    total_changes INTEGER NOT NULL DEFAULT 0,
    added_tables_count INTEGER NOT NULL DEFAULT 0,
    deleted_tables_count INTEGER NOT NULL DEFAULT 0,
    added_columns_count INTEGER NOT NULL DEFAULT 0,
    deleted_columns_count INTEGER NOT NULL DEFAULT 0,
    modified_columns_count INTEGER NOT NULL DEFAULT 0,
    constraint_changes_count INTEGER NOT NULL DEFAULT 0,
    relationship_changes_count INTEGER NOT NULL DEFAULT 0,
    overall_risk_score REAL NOT NULL DEFAULT 0.0,
    risk_level TEXT NOT NULL DEFAULT 'LOW',
    backward_compatible INTEGER NOT NULL DEFAULT 1,
    diff_summary_json TEXT NOT NULL,
    created_at TEXT NOT NULL,
    FOREIGN KEY (project_id) REFERENCES projects(id) ON DELETE CASCADE,
    FOREIGN KEY (base_schema_id) REFERENCES schemas(id) ON DELETE CASCADE,
    FOREIGN KEY (target_schema_id) REFERENCES schemas(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS schema_changes (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    comparison_id INTEGER NOT NULL,
    change_category TEXT NOT NULL,
    change_type TEXT NOT NULL,
    table_name TEXT NOT NULL,
    element_name TEXT DEFAULT '',
    before_value TEXT DEFAULT '',
    after_value TEXT DEFAULT '',
    severity TEXT NOT NULL DEFAULT 'LOW',
    is_breaking INTEGER NOT NULL DEFAULT 0,
    is_data_loss INTEGER NOT NULL DEFAULT 0,
    impact_summary TEXT DEFAULT '',
    details_json TEXT DEFAULT '{}',
    FOREIGN KEY (comparison_id) REFERENCES comparisons(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS risk_results (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    comparison_id INTEGER NOT NULL UNIQUE,
    risk_score REAL NOT NULL DEFAULT 0.0,
    risk_level TEXT NOT NULL DEFAULT 'LOW',
    breaking_changes_count INTEGER NOT NULL DEFAULT 0,
    data_loss_risks_count INTEGER NOT NULL DEFAULT 0,
    compatibility_issues_count INTEGER NOT NULL DEFAULT 0,
    dependency_impacts_count INTEGER NOT NULL DEFAULT 0,
    breaking_changes_json TEXT NOT NULL DEFAULT '[]',
    data_loss_risks_json TEXT NOT NULL DEFAULT '[]',
    compatibility_json TEXT NOT NULL DEFAULT '{}',
    dependency_impacts_json TEXT NOT NULL DEFAULT '[]',
    checklist_json TEXT NOT NULL DEFAULT '[]',
    recommendations_json TEXT NOT NULL DEFAULT '[]',
    created_at TEXT NOT NULL,
    FOREIGN KEY (comparison_id) REFERENCES comparisons(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS migration_scripts (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    comparison_id INTEGER NOT NULL,
    dialect TEXT NOT NULL DEFAULT 'postgres',
    forward_sql TEXT NOT NULL,
    rollback_sql TEXT NOT NULL,
    is_valid_syntax INTEGER NOT NULL DEFAULT 1,
    validation_notes_json TEXT NOT NULL DEFAULT '[]',
    rollback_feasibility TEXT NOT NULL DEFAULT 'REVERSIBLE',
    rollback_notes_json TEXT NOT NULL DEFAULT '[]',
    file_path TEXT DEFAULT '',
    rollback_file_path TEXT DEFAULT '',
    created_at TEXT NOT NULL,
    FOREIGN KEY (comparison_id) REFERENCES comparisons(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS reports (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    comparison_id INTEGER NOT NULL,
    report_title TEXT NOT NULL,
    report_format TEXT NOT NULL DEFAULT 'pdf',
    file_name TEXT NOT NULL,
    file_path TEXT NOT NULL,
    summary_json TEXT NOT NULL DEFAULT '{}',
    created_at TEXT NOT NULL,
    FOREIGN KEY (comparison_id) REFERENCES comparisons(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS analysis_history (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    project_id INTEGER,
    schema_id INTEGER,
    comparison_id INTEGER,
    action_type TEXT NOT NULL,
    title TEXT NOT NULL,
    risk_level TEXT DEFAULT 'INFO',
    risk_score REAL DEFAULT 0.0,
    details_json TEXT DEFAULT '{}',
    created_at TEXT NOT NULL,
    FOREIGN KEY (project_id) REFERENCES projects(id) ON DELETE SET NULL,
    FOREIGN KEY (schema_id) REFERENCES schemas(id) ON DELETE SET NULL,
    FOREIGN KEY (comparison_id) REFERENCES comparisons(id) ON DELETE SET NULL
);

CREATE INDEX IF NOT EXISTS idx_schemas_project ON schemas(project_id);
CREATE INDEX IF NOT EXISTS idx_tables_schema ON "tables"(schema_id);
CREATE INDEX IF NOT EXISTS idx_columns_table ON "columns"(table_id);
CREATE INDEX IF NOT EXISTS idx_comparisons_project ON comparisons(project_id);
CREATE INDEX IF NOT EXISTS idx_changes_comparison ON schema_changes(comparison_id);
CREATE INDEX IF NOT EXISTS idx_history_created ON analysis_history(created_at DESC);
