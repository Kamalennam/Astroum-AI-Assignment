"""Collect knowledge nodes linked to BFS hierarchy levels."""

from backend.database.queries import DatabaseQueries
from backend.pipeline.permission_compiler import PermissionContext


class KnowledgeCollector:
    """Collects knowledge nodes scoped to BFS-reachable hierarchy levels."""

    def __init__(self, queries: DatabaseQueries):
        self.queries = queries

    def collect(
        self,
        hierarchy_distances: dict[str, int],
        org_id: str,
        permissions: PermissionContext,
    ) -> tuple[list[dict], dict[str, int]]:
        """
        Collect knowledge nodes for reachable hierarchy levels.

        ADMIN users with unrestricted access collect all org nodes (data-driven via
        permission_rules). Other roles only receive nodes linked to BFS levels.
        """
        node_distances: dict[str, int] = {}

        if permissions.unrestricted:
            nodes = self.queries.get_knowledge_nodes_by_org(org_id)
            for node in nodes:
                hierarchy_id = node.get("hierarchy_level_id")
                node_distances[node["id"]] = hierarchy_distances.get(hierarchy_id, 0)
            return nodes, node_distances

        nodes = self.queries.get_knowledge_nodes_by_hierarchy_ids(
            list(hierarchy_distances.keys()),
            org_id,
        )
        for node in nodes:
            hierarchy_id = node.get("hierarchy_level_id")
            node_distances[node["id"]] = hierarchy_distances.get(hierarchy_id, 0)

        return nodes, node_distances
