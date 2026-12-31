"""Table dependency graph, topological order, and blast-radius analyzer."""
from __future__ import annotations

from collections import defaultdict, deque
from typing import Any


class DependencyAnalyzer:
    """Computes table dependency ordering, cycles, and downstream blast radius."""

    def analyze(self, normalized_schema: dict[str, Any]) -> dict[str, Any]:
        """Compute topological creation order, drop order, cycles, and per-table dependents."""
        tables = list(normalized_schema.get("tables", {}).keys())
        relationships = normalized_schema.get("relationships", [])

        # Edge: parent_table -> child_table (child depends on parent via FK)
        children_of: dict[str, set[str]] = defaultdict(set)
        parents_of: dict[str, set[str]] = defaultdict(set)

        for rel in relationships:
            src = rel["source_table"]
            tgt = rel["target_table"]
            if src in normalized_schema.get("tables", {}) and tgt in normalized_schema.get("tables", {}) and src != tgt:
                children_of[tgt].add(src)
                parents_of[src].add(tgt)

        # Kahn's algorithm for creation order (parents first)
        in_degree = {t: len(parents_of[t]) for t in tables}
        queue = deque(sorted(t for t in tables if in_degree[t] == 0))
        creation_order: list[str] = []

        while queue:
            node = queue.popleft()
            creation_order.append(node)
            for child in sorted(children_of[node]):
                in_degree[child] -= 1
                if in_degree[child] == 0:
                    queue.append(child)

        cyclic_tables = [t for t in tables if t not in creation_order]
        drop_order = list(reversed(creation_order)) + cyclic_tables

        # Transitive downstream impact (blast radius) per table
        blast_radius: dict[str, list[str]] = {}
        for tbl in tables:
            visited: set[str] = set()
            bfs = deque(sorted(children_of[tbl]))
            while bfs:
                curr = bfs.popleft()
                if curr not in visited:
                    visited.add(curr)
                    for nxt in sorted(children_of[curr]):
                        if nxt not in visited:
                            bfs.append(nxt)
            blast_radius[tbl] = sorted(visited)

        table_metrics = [
            {
                "table_name": tbl,
                "depends_on": sorted(parents_of[tbl]),
                "direct_dependents": sorted(children_of[tbl]),
                "transitive_dependents": blast_radius[tbl],
                "fan_in": len(children_of[tbl]),
                "fan_out": len(parents_of[tbl]),
                "blast_radius_count": len(blast_radius[tbl]),
            }
            for tbl in sorted(tables)
        ]

        return {
            "creation_order": creation_order + cyclic_tables,
            "drop_order": drop_order,
            "has_cycles": len(cyclic_tables) > 0,
            "cyclic_tables": cyclic_tables,
            "table_metrics": table_metrics,
            "blast_radius": blast_radius,
        }
