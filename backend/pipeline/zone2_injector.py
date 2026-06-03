"""Inject Zone-2 global knowledge nodes after BFS collection (in-memory)."""

from backend.pipeline.org_cache import OrgPipelineCache


class Zone2Injector:
    """Injects all zone=2 knowledge nodes; they bypass BFS but pass all filters."""

    def inject(
        self,
        nodes: list[dict],
        node_distances: dict[str, int],
        cache: OrgPipelineCache,
    ) -> tuple[list[dict], dict[str, int]]:
        merged: dict[str, dict] = {node["id"]: node for node in nodes}
        distances = dict(node_distances)
        max_distance = max(distances.values(), default=0)

        for node in cache.zone2_nodes:
            node_id = node["id"]
            if node_id not in merged:
                merged[node_id] = node
                hierarchy_id = node.get("hierarchy_level_id")
                distances[node_id] = distances.get(hierarchy_id, max_distance + 1)

        return list(merged.values()), distances
