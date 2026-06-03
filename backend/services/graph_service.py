"""Edge graph service for knowledge node relationships."""

from typing import Any

from backend.database.queries import DatabaseQueries


class GraphService:
    """Loads and exposes typed edge relationships between knowledge nodes."""

    VALID_EDGE_TYPES = {
        "SUPPORTS",
        "CONTRADICTS",
        "SUPERSEDES",
        "DERIVED_FROM",
        "REQUIRES",
    }

    def __init__(self, queries: DatabaseQueries | None = None):
        self.queries = queries

    def get_edges_for_nodes(
        self,
        node_ids: list[str],
        prefetched_edges: list[dict[str, Any]] | None = None,
    ) -> dict[str, list[dict]]:
        if not node_ids:
            return {}

        if prefetched_edges is not None:
            edges = prefetched_edges
        elif self.queries:
            edges = self.queries.get_edges_for_nodes(node_ids)
        else:
            edges = []

        node_set = set(node_ids)
        result: dict[str, list[dict]] = {node_id: [] for node_id in node_ids}
        seen_links: dict[str, set[tuple[str, str, str]]] = {
            node_id: set() for node_id in node_ids
        }

        for edge in edges:
            edge_type = edge.get("edge_type", "")
            if edge_type not in self.VALID_EDGE_TYPES:
                continue

            source_id = edge.get("source_id")
            target_id = edge.get("target_id")
            if source_id not in node_set and target_id not in node_set:
                continue

            if source_id in result:
                link_key = (edge_type, target_id, "outgoing")
                if link_key not in seen_links[source_id]:
                    seen_links[source_id].add(link_key)
                    result[source_id].append(
                        {
                            "edge_type": edge_type,
                            "peer_id": target_id,
                            "direction": "outgoing",
                        }
                    )
            if target_id in result:
                link_key = (edge_type, source_id, "incoming")
                if link_key not in seen_links[target_id]:
                    seen_links[target_id].add(link_key)
                    result[target_id].append(
                        {
                            "edge_type": edge_type,
                            "peer_id": source_id,
                            "direction": "incoming",
                        }
                    )

        return result

    def get_all_edges(self) -> list[dict]:
        if not self.queries:
            return []
        return self.queries.get_all_edges()
