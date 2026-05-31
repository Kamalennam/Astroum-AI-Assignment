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
        self.entry_point_resolver = EntryPointResolver(self.queries)
        self.bfs_traversal = BFSTraversal(self.queries)
        self.knowledge_collector = KnowledgeCollector(self.queries)
        self.zone2_injector = Zone2Injector(self.queries)
        self.five_check_filter = FiveCheckFilter(self.queries)
        self.candidate_assembler = CandidateAssembler(self.queries, self.graph_service)

    def run(self, user_id: str) -> PipelineResponse:
        total_start = time.perf_counter()

        user_data = self.queries.get_user(user_id)
        if not user_data:
            raise ValueError(f"User {user_id} not found")

        user = User(**user_data)
        org = self.queries.get_organization(user.org_id)
        org_config: dict[str, Any] = (org or {}).get("config") or {}

        # Phase 1: Permission compile
        t0 = time.perf_counter()
        permissions = PermissionCompiler.compile(user, org_config)
        permission_compile_ms = (time.perf_counter() - t0) * 1000

        # Phase 2: Entry point resolution
        entry_point = self.entry_point_resolver.resolve(user)

        # Phase 3: BFS upward traversal
        t0 = time.perf_counter()
        hierarchy_distances = self.bfs_traversal.traverse(entry_point, user.org_id)
        bfs_ms = (time.perf_counter() - t0) * 1000

        # Phase 4: Knowledge node collection (scoped to BFS hierarchy)
        bfs_nodes, node_distances = self.knowledge_collector.collect(
            hierarchy_distances, user.org_id, permissions
        )
        after_bfs = len(bfs_nodes)

        # Phase 5: Zone 2 injection
        t0 = time.perf_counter()
        combined_nodes, node_distances = self.zone2_injector.inject(
            bfs_nodes, node_distances, user.org_id
        )
        zone2_inject_ms = (time.perf_counter() - t0) * 1000
        after_zone2 = len(combined_nodes)

        # Phase 6-10: Five sequential checks
        derivability_threshold = float(org_config.get("derivability_threshold", 0.7))
        filtered_nodes, check_counts, check_timings = self.five_check_filter.filter_all(
            combined_nodes,
            user,
            permissions,
            derivability_threshold,
        )

        # Phase 11: Candidate assembly
        candidate_limit = int(
            permissions.role_rule.get("candidate_limit")
            or org_config.get("admin_candidate_limit" if permissions.unrestricted else "candidate_limit", 25)
        )
        assembled = self.candidate_assembler.assemble(
            filtered_nodes, node_distances, candidate_limit
        )
        final_count = len(assembled)

        total_ms = (time.perf_counter() - total_start) * 1000

        return PipelineResponse(
            user=user.id,
            role=user.role,
            entry_point=entry_point,
            pipeline_timing=PipelineTimingResponse(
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
                    distance_from_entry=node.get("distance_from_entry"),
                    compliance_tags=node.get("compliance_tags", []),
                    derivability_score=node.get("derivability_score", 0.0),
                    immutable=node.get("immutable", False),
                    edges=[EdgeResponse(**edge) for edge in node.get("edges", [])],
                )
                for node in assembled
            ],
        )
