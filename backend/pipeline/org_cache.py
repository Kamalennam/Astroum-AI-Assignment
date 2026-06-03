"""In-memory org graph snapshot for a single pipeline run (avoids N+1 Supabase calls)."""

from __future__ import annotations

import json
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
from typing import Any

from backend.database.queries import DatabaseQueries

def _dedupe_edges(edges: list[dict[str, Any]]) -> list[dict[str, Any]]:
    seen_ids: set[str] = set()
    seen_keys: set[tuple[Any, ...]] = set()
    unique: list[dict[str, Any]] = []
    for edge in edges:
        edge_id = edge.get("id")
        if edge_id:
            if edge_id in seen_ids:
                continue
            seen_ids.add(str(edge_id))
        else:
            key = (edge.get("source_id"), edge.get("target_id"), edge.get("edge_type"))
            if key in seen_keys:
                continue
            seen_keys.add(key)
        unique.append(edge)
    return unique


def _parse_org_config(config: Any) -> dict[str, Any]:
    if config is None:
        return {}
    if isinstance(config, str):
        try:
            return json.loads(config)
        except json.JSONDecodeError:
            return {}
    if isinstance(config, dict):
        return config
    return {}


class OrgPipelineCache:
    """
    Loads hierarchy + knowledge nodes once per pipeline request.

    BFS and permission checks use dict lookups (microseconds), not per-node HTTP.
    """

    __slots__ = (
        "org_id",
        "org_config",
        "hierarchy_levels",
        "hierarchy_by_id",
        "level_number_by_id",
        "all_knowledge_nodes",
        "nodes_by_hierarchy_id",
        "zone2_nodes",
        "all_edges",
    )

    def __init__(
        self,
        org_id: str,
        org_config: dict[str, Any],
        hierarchy_levels: list[dict[str, Any]],
        all_knowledge_nodes: list[dict[str, Any]],
        all_edges: list[dict[str, Any]],
    ):
        self.org_id = org_id
        self.org_config = org_config
        self.hierarchy_levels = hierarchy_levels
        self.hierarchy_by_id = {level["id"]: level for level in hierarchy_levels}
        self.level_number_by_id = {
            level["id"]: int(level["level_number"])
            for level in hierarchy_levels
            if level.get("level_number") is not None
        }
        self.all_knowledge_nodes = all_knowledge_nodes
        self.nodes_by_hierarchy_id: dict[str, list[dict[str, Any]]] = defaultdict(list)
        self.zone2_nodes: list[dict[str, Any]] = []
        for node in all_knowledge_nodes:
            hierarchy_id = node.get("hierarchy_level_id")
            if hierarchy_id:
                self.nodes_by_hierarchy_id[hierarchy_id].append(node)
            if int(node.get("zone") or 1) == 2:
                self.zone2_nodes.append(node)
        self.all_edges = all_edges

    @classmethod
    def load(cls, queries: DatabaseQueries, org_id: str) -> OrgPipelineCache:
        """Fetch org, hierarchy, nodes, and edges in parallel (4 HTTP round trips, not 4× serial)."""
        with ThreadPoolExecutor(max_workers=4) as pool:
            fut_org = pool.submit(queries.get_organization, org_id)
            fut_hierarchy = pool.submit(queries.get_hierarchy_levels, org_id)
            fut_nodes = pool.submit(queries.get_knowledge_nodes_by_org, org_id)
            fut_edges = pool.submit(queries.get_all_edges)
            org = fut_org.result()
            hierarchy_levels = fut_hierarchy.result()
            all_knowledge_nodes = fut_nodes.result()
            all_edges = fut_edges.result()

        org_config = _parse_org_config((org or {}).get("config"))
        deduped_edges = _dedupe_edges(all_edges)
        return cls(org_id, org_config, hierarchy_levels, all_knowledge_nodes, deduped_edges)

    def org_wide_departments(self, user_department: str | None = None) -> frozenset[str]:
        """
        Departments that map to cross-cutting hierarchy rows (department IS NULL).

        Derived from the graph: if the user's department has no hierarchy row,
        treat them as org-wide (e.g. admin). Optional override via organizations.config.
        """
        entry_cfg = self.org_config.get("entry_point") or {}
        custom = entry_cfg.get("org_wide_departments")
        if isinstance(custom, list) and custom:
            return frozenset(str(d).lower() for d in custom)

        departments_on_graph = {
            str(level.get("department")).lower()
            for level in self.hierarchy_levels
            if level.get("department")
        }
        if user_department and user_department.lower() not in departments_on_graph:
            return frozenset({user_department.lower()})
        return frozenset()

    def get_level_number(self, hierarchy_id: str | None) -> int | None:
        if not hierarchy_id:
            return None
        return self.level_number_by_id.get(hierarchy_id)

    def children_by_parent_id(self) -> dict[str, list[str]]:
        """DAG child index: parent hierarchy id -> child ids (multi-parent children listed under each parent)."""
        children: dict[str, list[str]] = defaultdict(list)
        for level in self.hierarchy_levels:
            child_id = level["id"]
            for parent_id in level.get("parent_ids") or []:
                if parent_id:
                    children[parent_id].append(child_id)
        return dict(children)
