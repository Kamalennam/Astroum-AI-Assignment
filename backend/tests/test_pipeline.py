"""Pipeline integration tests using in-memory seed data."""

import pytest

from backend.models.user import User
from backend.pipeline.bfs_traversal import BFSTraversal
from backend.pipeline.entry_point_resolver import EntryPointResolver
from backend.services.pipeline_service import PipelineService
from backend.tests.fixtures.in_memory_db import InMemoryDatabaseQueries


class TestEntryPointResolution:
    def test_priya_entry_point(self, seed_db: InMemoryDatabaseQueries):
        user = User(**seed_db.get_user("U-PRIYA"))
        resolver = EntryPointResolver(seed_db)
        assert resolver.resolve(user) == "HL-10-ORTHO-W"

    def test_vikram_entry_point(self, seed_db: InMemoryDatabaseQueries):
        user = User(**seed_db.get_user("U-VIKRAM"))
        resolver = EntryPointResolver(seed_db)
        assert resolver.resolve(user) == "HL-05-ORTHO"

    def test_suresh_entry_point(self, seed_db: InMemoryDatabaseQueries):
        user = User(**seed_db.get_user("U-SURESH"))
        resolver = EntryPointResolver(seed_db)
        assert resolver.resolve(user) == "HL-01"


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
        assert 14 <= result.funnel.final <= 24

    def test_suresh_funnel(self, pipeline: PipelineService):
        result = pipeline.run("U-SURESH")
        assert result.entry_point == "HL-01"
        assert 35 <= result.funnel.final <= 45

    def test_response_format(self, pipeline: PipelineService):
        result = pipeline.run("U-PRIYA")
        payload = result.model_dump()
        assert set(payload.keys()) == {
            "user",
            "role",
            "entry_point",
            "pipeline_timing",
            "funnel",
            "candidate_set",
        }
        timing = payload["pipeline_timing"]
        assert set(timing.keys()) == {
            "permission_compile_ms",
            "bfs_ms",
            "zone2_inject_ms",
            "check1_ms",
            "check2_ms",
            "check3_ms",
            "check4_ms",
            "check5_ms",
            "total_ms",
        }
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
        bfs = BFSTraversal(seed_db)
        distances = bfs.traverse("HL-08-POST-TKR", "supra")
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
