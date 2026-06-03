"""Pipeline orchestration service."""

import time
from typing import Any

from backend.database.queries import DatabaseQueries
from backend.models.user import User
from backend.pipeline import (
    BFSTraversal,
    CandidateAssembler,
    EntryPointResolver,
    FiveCheckFilter,
    KnowledgeCollector,
    PermissionCompiler,
    Zone2Injector,
)
from backend.pipeline.org_cache import OrgPipelineCache
from backend.pipeline.role_policy import should_collect_descendants
from backend.schemas.candidate_response import (
    CandidateNodeResponse,
    EdgeResponse,
    PipelineFunnelResponse,
    PipelineResponse,
    PipelineTimingResponse,
)
from backend.services.graph_service import GraphService


class PipelineService:
    """Orchestrates the deterministic rules engine pipeline."""

    def __init__(self, queries: DatabaseQueries | None = None):
        self.queries = queries or DatabaseQueries()
        self.graph_service = GraphService(self.queries)
        self.entry_point_resolver = EntryPointResolver()
        self.bfs_traversal = BFSTraversal()
        self.knowledge_collector = KnowledgeCollector()
        self.zone2_injector = Zone2Injector()
        self.five_check_filter = FiveCheckFilter()
        self.candidate_assembler = CandidateAssembler(self.graph_service)

    def run(self, user_id: str, *, include_zone2: bool = True) -> PipelineResponse:
        total_start = time.perf_counter()

        user_data = self.queries.get_user(user_id)
        if not user_data:
            raise ValueError(f"User {user_id} not found")

        user = User(**user_data)

        # Single bulk load: hierarchy, nodes, edges, org config (3–4 queries total)
        t0 = time.perf_counter()
        cache = OrgPipelineCache.load(self.queries, user.org_id)
        cache_load_ms = (time.perf_counter() - t0) * 1000

        org_config: dict[str, Any] = cache.org_config
        total_nodes = len(cache.all_knowledge_nodes)

        t0 = time.perf_counter()
        permissions = PermissionCompiler.compile(user, org_config)
        permission_compile_ms = (time.perf_counter() - t0) * 1000

        entry_point = self.entry_point_resolver.resolve(user, cache)

        include_descendants = should_collect_descendants(user.role, org_config)

        t0 = time.perf_counter()
        hierarchy_distances = self.bfs_traversal.traverse(
            entry_point,
            cache.hierarchy_by_id,
            include_descendants=include_descendants,
            children_by_parent=(
                cache.children_by_parent_id() if include_descendants else None
            ),
        )
        bfs_ms = (time.perf_counter() - t0) * 1000

        bfs_nodes, node_distances = self.knowledge_collector.collect(
            hierarchy_distances, cache, permissions
        )
        after_bfs = len(bfs_nodes)

        t0 = time.perf_counter()
        if include_zone2:
            combined_nodes, node_distances = self.zone2_injector.inject(
                bfs_nodes, node_distances, cache
            )
        else:
            combined_nodes = list(bfs_nodes)
        zone2_inject_ms = (time.perf_counter() - t0) * 1000
        after_zone2 = len(combined_nodes)

        derivability_threshold = float(org_config.get("derivability_threshold", 0.7))
        filtered_nodes, check_counts, check_timings = self.five_check_filter.filter_all(
            combined_nodes,
            user,
            permissions,
            derivability_threshold,
            level_number_by_id=cache.level_number_by_id,
        )

        candidate_limit = int(
            permissions.role_rule.get("candidate_limit")
            or org_config.get(
                "admin_candidate_limit" if permissions.unrestricted else "candidate_limit",
                25,
            )
        )
        assembled = self.candidate_assembler.assemble(
            filtered_nodes, node_distances, candidate_limit, cache
        )
        final_count = len(assembled)

        total_ms = (time.perf_counter() - total_start) * 1000

        return PipelineResponse(
            user=user.id,
            user_name=user.name,
            role=user.role,
            department=user.department,
            ceiling_level=user.ceiling_level,
            entry_point=entry_point,
            include_zone2=include_zone2,
            reachable_hierarchy_ids=sorted(hierarchy_distances.keys()),
            pipeline_timing=PipelineTimingResponse(
                cache_load_ms=round(cache_load_ms, 2),
                permission_compile_ms=round(permission_compile_ms, 2),
                bfs_ms=round(bfs_ms, 2),
                zone2_inject_ms=round(zone2_inject_ms, 2),
                check1_ms=round(check_timings["check1_ms"], 2),
                check2_ms=round(check_timings["check2_ms"], 2),
                check3_ms=round(check_timings["check3_ms"], 2),
                check4_ms=round(check_timings["check4_ms"], 2),
                check5_ms=round(check_timings["check5_ms"], 2),
                total_ms=round(total_ms, 2),
            ),
            funnel=PipelineFunnelResponse(
                total_nodes=total_nodes,
                after_bfs=after_bfs,
                after_zone2=after_zone2,
                after_check1=check_counts["after_check1"],
                after_check2=check_counts["after_check2"],
                after_check3=check_counts["after_check3"],
                after_check4=check_counts["after_check4"],
                after_check5=check_counts["after_check5"],
                final=final_count,
            ),
            candidate_set=[
                CandidateNodeResponse(
                    id=node["id"],
                    title=node["title"],
                    content=node["content"],
                    importance=node["importance"],
                    zone=node["zone"],
                    type=node["type"],
                    status=node["status"],
                    hierarchy_level_id=node.get("hierarchy_level_id"),
                    hierarchy_level=node.get("hierarchy_level"),
                    distance_from_entry=node.get("distance_from_entry"),
                    compression_hint=node.get("compression_hint", "FULL"),
                    compliance_tags=node.get("compliance_tags", []),
                    derivability_score=node.get("derivability_score", 0.0),
                    immutable=node.get("immutable", False),
                    edges=[EdgeResponse(**edge) for edge in node.get("edges", [])],
                )
                for node in assembled
            ],
        )
