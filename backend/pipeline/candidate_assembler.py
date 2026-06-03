"""Assemble final candidate set with edges and org-configurable limit."""

from backend.pipeline.five_check_filter import FiveCheckFilter
from backend.pipeline.org_cache import OrgPipelineCache
from backend.services.graph_service import GraphService


class CandidateAssembler:
    """Sorts by importance and applies candidate limit from org config."""

    def __init__(self, graph_service: GraphService):
        self.graph_service = graph_service

    @staticmethod
    def compression_hint(distance: int | None) -> str:
        if distance is None:
            return "CONSTRAINT_ONLY"
        if distance <= 1:
            return "FULL"
        if distance == 2:
            return "COMPRESSED"
        return "CONSTRAINT_ONLY"

    def assemble(
        self,
        filtered_nodes: list[dict],
        node_distances: dict[str, int],
        candidate_limit: int,
        cache: OrgPipelineCache,
    ) -> list[dict]:
        nodes = FiveCheckFilter.mark_immutable(filtered_nodes)
        nodes.sort(key=lambda node: float(node.get("importance") or 0), reverse=True)
        top_nodes = nodes[:candidate_limit]

        node_ids = [node["id"] for node in top_nodes]
        edge_map = self.graph_service.get_edges_for_nodes(
            node_ids, prefetched_edges=cache.all_edges
        )

        candidates: list[dict] = []
        for node in top_nodes:
            node_id = node["id"]
            distance = node_distances.get(node_id)
            hierarchy_id = node.get("hierarchy_level_id")
            level_number = cache.get_level_number(hierarchy_id)

            candidates.append(
                {
                    "id": node_id,
                    "title": node.get("title", ""),
                    "content": node.get("content", ""),
                    "importance": float(node.get("importance") or 0),
                    "zone": int(node.get("zone") or 1),
                    "type": node.get("type", "FACT"),
                    "status": node.get("status", "ACTIVE"),
                    "hierarchy_level_id": hierarchy_id,
                    "hierarchy_level": level_number,
                    "distance_from_entry": distance,
                    "compression_hint": self.compression_hint(distance),
                    "compliance_tags": list(node.get("compliance_tags") or []),
                    "derivability_score": float(node.get("derivability_score") or 0),
                    "immutable": bool(node.get("immutable", False)),
                    "edges": edge_map.get(node_id, []),
                }
            )

        return candidates
