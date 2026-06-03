"""Collect knowledge nodes linked to BFS hierarchy levels (in-memory)."""

from backend.pipeline.org_cache import OrgPipelineCache
from backend.pipeline.permission_compiler import PermissionContext


class KnowledgeCollector:
    """Collects knowledge nodes scoped to BFS-reachable hierarchy levels."""

    def collect(
        self,
        hierarchy_distances: dict[str, int],
        cache: OrgPipelineCache,
        permissions: PermissionContext,
    ) -> tuple[list[dict], dict[str, int]]:
        """
        Collect knowledge nodes for reachable hierarchy levels from org cache.

        ADMIN users with unrestricted access use all org nodes from cache.
        """
        node_distances: dict[str, int] = {}

        if permissions.unrestricted:
            nodes = list(cache.all_knowledge_nodes)
            for node in nodes:
                hierarchy_id = node.get("hierarchy_level_id")
                node_distances[node["id"]] = hierarchy_distances.get(hierarchy_id, 0)
            return nodes, node_distances

        nodes: list[dict] = []
        for hierarchy_id in hierarchy_distances:
            for node in cache.nodes_by_hierarchy_id.get(hierarchy_id, ()):
                nodes.append(node)
                node_distances[node["id"]] = hierarchy_distances[hierarchy_id]

        return nodes, node_distances
