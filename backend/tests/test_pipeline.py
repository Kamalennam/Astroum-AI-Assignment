"""Pipeline integration tests using in-memory seed data."""

import pytest

from backend.models.user import User
from backend.pipeline.bfs_traversal import BFSTraversal
from backend.pipeline.entry_point_resolver import EntryPointResolver
from backend.pipeline.org_cache import OrgPipelineCache
from backend.services.pipeline_service import PipelineService
from backend.tests.fixtures.in_memory_db import InMemoryDatabaseQueries


class TestEntryPointResolution:
    def test_priya_entry_point(self, seed_db: InMemoryDatabaseQueries):
        user = User(**seed_db.get_user("U-PRIYA"))
        cache = OrgPipelineCache.load(seed_db, "supra")
        resolver = EntryPointResolver()
        assert resolver.resolve(user, cache) == "HL-10-ORTHO-W"

    def test_vikram_entry_point(self, seed_db: InMemoryDatabaseQueries):
        user = User(**seed_db.get_user("U-VIKRAM"))
        cache = OrgPipelineCache.load(seed_db, "supra")
        resolver = EntryPointResolver()
        assert resolver.resolve(user, cache) == "HL-05-ORTHO"

    def test_suresh_entry_point(self, seed_db: InMemoryDatabaseQueries):
        user = User(**seed_db.get_user("U-SURESH"))
        cache = OrgPipelineCache.load(seed_db, "supra")
        resolver = EntryPointResolver()
        assert resolver.resolve(user, cache) == "HL-01"


class TestPipelineFunnel:
    def test_priya_funnel(self, pipeline: PipelineService):
        result = pipeline.run("U-PRIYA")
        assert result.entry_point == "HL-10-ORTHO-W"
        assert result.role == "VIEWER"
        assert 15 <= result.funnel.after_bfs <= 25
        assert 25 <= result.funnel.after_zone2 <= 35
        assert 10 <= result.funnel.final <= 20
        assert result.funnel.final == len(result.candidate_set)

    def test_vikram_funnel(self, pipeline: PipelineService):
        result = pipeline.run("U-VIKRAM")
        assert result.entry_point == "HL-05-ORTHO"
        assert 16 <= result.funnel.final <= 28

    def test_vikram_sees_more_than_priya(self, pipeline: PipelineService):
        priya = pipeline.run("U-PRIYA")
        vikram = pipeline.run("U-VIKRAM")
        assert vikram.funnel.final > priya.funnel.final
        assert vikram.funnel.after_bfs >= priya.funnel.after_bfs

    def test_suresh_funnel(self, pipeline: PipelineService):
        result = pipeline.run("U-SURESH")
        assert result.entry_point == "HL-01"
        assert 35 <= result.funnel.final <= 45

    def test_response_format(self, pipeline: PipelineService):
        result = pipeline.run("U-PRIYA")
        payload = result.model_dump()
        assert "user" in payload
        assert "funnel" in payload
        assert "candidate_set" in payload
        assert payload["funnel"]["total_nodes"] == 50
        timing = payload["pipeline_timing"]
        assert "cache_load_ms" in timing
        assert "total_ms" in timing
        assert timing["bfs_ms"] < 50, "BFS should be in-memory after org cache preload"
        funnel = payload["funnel"]
        assert "final" in funnel
        assert funnel["final"] == len(payload["candidate_set"])


class TestDynamicUsers:
    def test_new_cardiology_viewer_without_code_changes(
        self, seed_db: InMemoryDatabaseQueries
    ):
        seed_db.add_user(
            {
                "id": "U-CARD-VIEW",
                "org_id": "supra",
                "name": "Cardiology Viewer",
                "role": "VIEWER",
                "department": "cardiology",
                "ceiling_level": 8,
                "write_ceiling": None,
                "compliance_clearance": [],
                "status": "ACTIVE",
            }
        )
        service = PipelineService(queries=seed_db)
        result = service.run("U-CARD-VIEW")
        assert result.entry_point == "HL-08-CARDIO-CCU"
        assert result.funnel.final > 0

    def test_new_paediatrics_editor_without_code_changes(
        self, seed_db: InMemoryDatabaseQueries
    ):
        seed_db.add_user(
            {
                "id": "U-PAED-EDIT",
                "org_id": "supra",
                "name": "Paediatrics Editor",
                "role": "EDITOR",
                "department": "paediatrics",
                "ceiling_level": 10,
                "write_ceiling": 10,
                "compliance_clearance": [],
                "status": "ACTIVE",
            }
        )
        service = PipelineService(queries=seed_db)
        result = service.run("U-PAED-EDIT")
        assert result.entry_point == "HL-10-PAEDS-W"
        assert result.funnel.final > 0

    def test_new_auditor_without_code_changes(self, seed_db: InMemoryDatabaseQueries):
        seed_db.add_user(
            {
                "id": "U-AUDIT-NEW",
                "org_id": "supra",
                "name": "Compliance Auditor",
                "role": "AUDITOR",
                "department": "admin",
                "ceiling_level": 3,
                "write_ceiling": None,
                "compliance_clearance": ["MNPI", "CONFIDENTIAL"],
                "status": "ACTIVE",
            }
        )
        service = PipelineService(queries=seed_db)
        result = service.run("U-AUDIT-NEW")
        assert result.funnel.final > 0
        assert result.role == "AUDITOR"


class TestBFSAndFilters:
    def test_bfs_supports_multi_parent_dag(self, seed_db: InMemoryDatabaseQueries):
        cache = OrgPipelineCache.load(seed_db, "supra")
        bfs = BFSTraversal()
        distances = bfs.traverse("HL-08-POST-TKR", cache.hierarchy_by_id)
        assert "HL-05-ORTHO" in distances
        assert "HL-05-SURG" in distances

    def test_legal_hold_is_immutable(self, pipeline: PipelineService):
        result = pipeline.run("U-SURESH")
        legal_hold = [n for n in result.candidate_set if n.status == "LEGAL_HOLD"]
        assert legal_hold
        assert all(node.immutable for node in legal_hold)

    def test_candidate_set_sorted_by_importance(self, pipeline: PipelineService):
        result = pipeline.run("U-PRIYA")
        importances = [node.importance for node in result.candidate_set]
        assert importances == sorted(importances, reverse=True)

    def test_edges_loaded(self, pipeline: PipelineService):
        result = pipeline.run("U-PRIYA")
        nodes_with_edges = [n for n in result.candidate_set if n.edges]
        assert nodes_with_edges

    def test_zone2_toggle(self, pipeline: PipelineService):
        with_zone2 = pipeline.run("U-PRIYA", include_zone2=True)
        without_zone2 = pipeline.run("U-PRIYA", include_zone2=False)
        assert with_zone2.funnel.after_zone2 >= without_zone2.funnel.after_zone2
        assert len(with_zone2.candidate_set) >= len(without_zone2.candidate_set)

    def test_compression_hint_present(self, pipeline: PipelineService):
        result = pipeline.run("U-PRIYA")
        assert all(node.compression_hint for node in result.candidate_set)

    def test_pharmacist_entry_point(self, pipeline: PipelineService):
        result = pipeline.run("U-RAVI")
        assert result.entry_point == "HL-06-PHARM"

    def test_bfs_timing_in_memory(self, pipeline: PipelineService):
        result = pipeline.run("U-PRIYA")
        assert result.pipeline_timing.bfs_ms < 10
        assert result.pipeline_timing.total_ms < 500


class TestEdgeCases:
    """Security and DAG edge cases from the assessment thinking guide."""

    def test_priya_has_no_cross_department_leakage(
        self, pipeline: PipelineService, seed_db: InMemoryDatabaseQueries
    ):
        result = pipeline.run("U-PRIYA")
        blocked_depts = {"cardiology", "paediatrics", "icu", "medicine", "surgery"}
        blocked_ids = {
            node["id"]
            for node in seed_db.get_knowledge_nodes_by_org("supra")
            if (node.get("department") or "").lower() in blocked_depts
        }
        result_ids = {node.id for node in result.candidate_set}
        assert not result_ids & blocked_ids

    def test_priya_excludes_superseded_and_high_derivability(
        self, pipeline: PipelineService
    ):
        result = pipeline.run("U-PRIYA")
        ids = {node.id for node in result.candidate_set}
        assert "N-M08" not in ids
        assert "N-D01" not in ids
        assert "N-D04" not in ids

    def test_vikram_mnpi_budget_not_confidential_vendor(
        self, pipeline: PipelineService
    ):
        result = pipeline.run("U-VIKRAM")
        ids = {node.id for node in result.candidate_set}
        assert "N-O11" in ids
        assert "N-O12" not in ids

    def test_hod_subtree_includes_ward_hierarchy(
        self, seed_db: InMemoryDatabaseQueries
    ):
        cache = OrgPipelineCache.load(seed_db, "supra")
        bfs = BFSTraversal()
        up_only = bfs.traverse("HL-05-ORTHO", cache.hierarchy_by_id)
        with_sub = bfs.traverse(
            "HL-05-ORTHO",
            cache.hierarchy_by_id,
            include_descendants=True,
            children_by_parent=cache.children_by_parent_id(),
        )
        assert "HL-10-ORTHO-W" not in up_only
        assert "HL-10-ORTHO-W" in with_sub

    def test_bfs_cycle_safe(self):
        hierarchy = {
            "A": {"id": "A", "parent_ids": ["C"], "level_number": 1},
            "B": {"id": "B", "parent_ids": ["A"], "level_number": 2},
            "C": {"id": "C", "parent_ids": ["B"], "level_number": 3},
        }
        distances = BFSTraversal().traverse("A", hierarchy)
        assert len(distances) == 3

    def test_unknown_user_raises(self, pipeline: PipelineService):
        with pytest.raises(ValueError, match="not found"):
            pipeline.run("U-DOES-NOT-EXIST")

    def test_auditor_mnpi_clearance(self, seed_db: InMemoryDatabaseQueries):
        seed_db.add_user(
            {
                "id": "U-AUDIT-CARD",
                "org_id": "supra",
                "name": "Cardiology Auditor",
                "role": "AUDITOR",
                "department": "cardiology",
                "ceiling_level": 8,
                "write_ceiling": None,
                "compliance_clearance": ["MNPI", "CONFIDENTIAL"],
                "status": "ACTIVE",
            }
        )
        service = PipelineService(queries=seed_db)
        result = service.run("U-AUDIT-CARD")
        ids = {node.id for node in result.candidate_set}
        assert "N-C04" in ids
