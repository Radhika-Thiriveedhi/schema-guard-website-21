"""Database persistence model for SchemaGuard projects."""
from __future__ import annotations

from typing import Any, Optional

from database.db import execute_query, query_all, query_one
from utils.date_utils import utc_now_iso
from utils.security import slugify


class ProjectModel:
    """Data access operations for the projects table."""

    @staticmethod
    def list_all() -> list[dict[str, Any]]:
        """Return all projects ordered by recent updates, with schema and comparison counts."""
        sql = """
            SELECT p.*,
                   (SELECT COUNT(*) FROM schemas s WHERE s.project_id = p.id) AS schema_count,
                   (SELECT COUNT(*) FROM comparisons c WHERE c.project_id = p.id) AS comparison_count,
                   (SELECT MAX(c.overall_risk_score) FROM comparisons c WHERE c.project_id = p.id) AS max_risk_score
            FROM projects p
            ORDER BY p.updated_at DESC, p.id DESC
        """
        return query_all(sql)

    @staticmethod
    def get_by_id(project_id: int) -> Optional[dict[str, Any]]:
        """Fetch a single project by primary key."""
        sql = """
            SELECT p.*,
                   (SELECT COUNT(*) FROM schemas s WHERE s.project_id = p.id) AS schema_count,
                   (SELECT COUNT(*) FROM comparisons c WHERE c.project_id = p.id) AS comparison_count
            FROM projects p
            WHERE p.id = ?
        """
        return query_one(sql, (project_id,))

    @staticmethod
    def get_by_slug(slug: str) -> Optional[dict[str, Any]]:
        """Fetch a project by URL slug."""
        return query_one("SELECT * FROM projects WHERE slug = ?", (slug,))

    @staticmethod
    def create(
        name: str,
        description: str = "",
        default_dialect: str = "postgres",
        environment: str = "production",
        owner_team: str = "Platform Data Engineering",
    ) -> int:
        """Create a new project record and return its ID."""
        now = utc_now_iso()
        base_slug = slugify(name)
        slug = base_slug
        suffix = 2
        while ProjectModel.get_by_slug(slug) is not None:
            slug = f"{base_slug}-{suffix}"
            suffix += 1
        sql = """
            INSERT INTO projects (name, slug, description, default_dialect, environment, owner_team, created_at, updated_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """
        return execute_query(
            sql,
            (name.strip(), slug, description.strip(), default_dialect, environment, owner_team.strip(), now, now),
        )

    @staticmethod
    def touch(project_id: int) -> None:
        """Update the project's updated_at timestamp."""
        execute_query("UPDATE projects SET updated_at = ? WHERE id = ?", (utc_now_iso(), project_id))

    @staticmethod
    def delete(project_id: int) -> None:
        """Delete a project and cascade to its schemas and comparisons."""
        execute_query("DELETE FROM projects WHERE id = ?", (project_id,))
