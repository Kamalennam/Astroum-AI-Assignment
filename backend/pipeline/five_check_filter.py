"""Five sequential filter checks on the knowledge node candidate pool."""

import time
from datetime import datetime, timezone
from typing import Any

from backend.database.queries import DatabaseQueries
from backend.models.user import User
from backend.pipeline.permission_compiler import PermissionCompiler, PermissionContext


class FiveCheckFilter:
    """Applies isolation, compliance, permission, temporal, and derivability checks."""

    def __init__(self, queries: DatabaseQueries):
        self.queries = queries

    def filter_all(
        self,
        nodes: list[dict],
        user: User,
        permissions: PermissionContext,
        derivability_threshold: float,
    ) -> tuple[list[dict], dict[str, int], dict[str, float]]:
        timings: dict[str, float] = {}
        counts: dict[str, int] = {"after_bfs": len(nodes)}

        t0 = time.perf_counter()
        current = self.check_1_isolation(nodes, user.org_id)
        timings["check1_ms"] = (time.perf_counter() - t0) * 1000
        counts["after_check1"] = len(current)

        t0 = time.perf_counter()
        current = self.check_2_compliance(current, permissions.compliance_clearance)
        timings["check2_ms"] = (time.perf_counter() - t0) * 1000
        counts["after_check2"] = len(current)

        t0 = time.perf_counter()
        current = self.check_3_permission(current, permissions)
        timings["check3_ms"] = (time.perf_counter() - t0) * 1000
        counts["after_check3"] = len(current)

        t0 = time.perf_counter()
        current = self.check_4_temporal(current)
        timings["check4_ms"] = (time.perf_counter() - t0) * 1000
        counts["after_check4"] = len(current)

        t0 = time.perf_counter()
        current = self.check_5_derivability(current, derivability_threshold)
        timings["check5_ms"] = (time.perf_counter() - t0) * 1000
        counts["after_check5"] = len(current)

        return current, counts, timings

    def check_1_isolation(self, nodes: list[dict], org_id: str) -> list[dict]:
        return [node for node in nodes if node.get("org_id") == org_id]

    def check_2_compliance(
        self,
        nodes: list[dict],
        compliance_clearance: frozenset[str],
    ) -> list[dict]:
        filtered: list[dict] = []
        for node in nodes:
            node_tags = {tag.upper() for tag in (node.get("compliance_tags") or [])}
            if not node_tags or node_tags.issubset(compliance_clearance):
                filtered.append(node)
        return filtered

    def check_3_permission(
        self,
        nodes: list[dict],
        permissions: PermissionContext,
    ) -> list[dict]:
        filtered: list[dict] = []
        hierarchy_cache: dict[str, dict | None] = {}

        for node in nodes:
            hierarchy_id = node.get("hierarchy_level_id")
            level_number: int | None = None
            if hierarchy_id:
                if hierarchy_id not in hierarchy_cache:
                    hierarchy_cache[hierarchy_id] = self.queries.get_hierarchy_level(
                        hierarchy_id
                    )
                hierarchy = hierarchy_cache[hierarchy_id]
                if hierarchy:
                    level_number = hierarchy.get("level_number")

            if not PermissionCompiler.can_access_hierarchy(permissions, level_number):
                continue
            if not PermissionCompiler.can_access_node(
                permissions,
                node.get("title", ""),
                node.get("type", ""),
            ):
                continue
            filtered.append(node)

        return filtered

    def check_4_temporal(self, nodes: list[dict]) -> list[dict]:
        now = datetime.now(timezone.utc)
        filtered: list[dict] = []

        for node in nodes:
            status = (node.get("status") or "ACTIVE").upper()
            if status in {"SUPERSEDED", "EXPIRED"}:
                continue

            valid_until = node.get("valid_until")
            if valid_until and status != "LEGAL_HOLD":
                valid_until_dt = datetime.fromisoformat(
                    str(valid_until).replace("Z", "+00:00")
                )
                if valid_until_dt.tzinfo is None:
                    valid_until_dt = valid_until_dt.replace(tzinfo=timezone.utc)
                if valid_until_dt < now:
                    continue

            filtered.append(node)

        return filtered

    def check_5_derivability(
        self,
        nodes: list[dict],
        threshold: float,
    ) -> list[dict]:
        return [
            node
            for node in nodes
            if float(node.get("derivability_score") or 0) <= threshold
        ]

    @staticmethod
    def mark_immutable(nodes: list[dict]) -> list[dict]:
        """LEGAL_HOLD nodes remain visible but are flagged immutable."""
        result: list[dict] = []
        for node in nodes:
            enriched = dict(node)
            enriched["immutable"] = (node.get("status") or "").upper() == "LEGAL_HOLD"
            result.append(enriched)
        return result
