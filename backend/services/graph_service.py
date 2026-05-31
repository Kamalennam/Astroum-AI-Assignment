"""Edge graph service for knowledge node relationships."""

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

    def __init__(self, queries: DatabaseQueries):
        self.queries = queries

    def get_edges_for_nodes(self, node_ids: list[str]) -> dict[str, list[dict]]:
        if not node_ids:
            return {}

        edges = self.queries.get_edges_for_nodes(node_ids)
        result: dict[str, list[dict]] = {node_id: [] for node_id in node_ids}

        for edge in edges:
            edge_type = edge.get("edge_type", "")
            if edge_type not in self.VALID_EDGE_TYPES:
                continue

            source_id = edge.get("source_id")
            target_id = edge.get("target_id")

            if source_id in result:
                result[source_id].append(
                    {
                        "edge_type": edge_type,
                        "peer_id": target_id,
                        "direction": "outgoing",
                    }
                )
            if target_id in result:
                result[target_id].append(
                    {
                        "edge_type": edge_type,
                        "peer_id": source_id,
                        "direction": "incoming",
                    }
                )

        return result

    def get_all_edges(self) -> list[dict]:
        return self.queries.get_all_edges()
