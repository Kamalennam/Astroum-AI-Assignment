"""In-memory database repository for deterministic tests."""

from __future__ import annotations

from typing import Any

from backend.database.queries import DatabaseQueries
from backend.tests.fixtures.seed_loader import load_seed_data


class InMemoryDatabaseQueries(DatabaseQueries):
    """Supabase-free repository backed by parsed seed.sql data."""

    def __init__(self, seed: dict[str, list[dict[str, Any]]] | None = None):
        self._seed = seed or load_seed_data()
        self.supabase = None  # type: ignore[assignment]

    def get_user(self, user_id: str) -> dict[str, Any] | None:
        return next((u for u in self._seed["users"] if u["id"] == user_id), None)

    def get_organization(self, org_id: str) -> dict[str, Any] | None:
        return next((o for o in self._seed["organizations"] if o["id"] == org_id), None)

    def get_hierarchy_level(self, hierarchy_id: str) -> dict[str, Any] | None:
        return next(
            (h for h in self._seed["hierarchy_levels"] if h["id"] == hierarchy_id),
            None,
        )

    def get_hierarchy_levels(self, org_id: str) -> list[dict[str, Any]]:
        return [h for h in self._seed["hierarchy_levels"] if h["org_id"] == org_id]

    def get_knowledge_nodes_by_org(self, org_id: str) -> list[dict[str, Any]]:
        return [n for n in self._seed["knowledge_nodes"] if n["org_id"] == org_id]

    def get_knowledge_nodes_by_hierarchy_ids(
        self,
        hierarchy_ids: list[str],
        org_id: str,
    ) -> list[dict[str, Any]]:
        hierarchy_set = set(hierarchy_ids)
        return [
            n
            for n in self._seed["knowledge_nodes"]
            if n["org_id"] == org_id and n.get("hierarchy_level_id") in hierarchy_set
        ]

    def get_zone2_knowledge_nodes(self, org_id: str) -> list[dict[str, Any]]:
        return [
            n
            for n in self._seed["knowledge_nodes"]
            if n["org_id"] == org_id and int(n.get("zone") or 1) == 2
        ]

    def get_knowledge_nodes_by_ids(self, node_ids: list[str]) -> list[dict[str, Any]]:
        node_set = set(node_ids)
        return [n for n in self._seed["knowledge_nodes"] if n["id"] in node_set]

    def get_all_edges(self) -> list[dict[str, Any]]:
        return list(self._seed["edges"])

    def get_edges_for_nodes(self, node_ids: list[str]) -> list[dict[str, Any]]:
        node_set = set(node_ids)
        return [
            e
            for e in self._seed["edges"]
            if e.get("source_id") in node_set or e.get("target_id") in node_set
        ]

    def add_user(self, user: dict[str, Any]) -> None:
        self._seed["users"].append(user)

    def add_knowledge_node(self, node: dict[str, Any]) -> None:
        self._seed["knowledge_nodes"].append(node)

    def add_hierarchy_level(self, level: dict[str, Any]) -> None:
        self._seed["hierarchy_levels"].append(level)
