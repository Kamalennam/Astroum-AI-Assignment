"""Database queries for the Rules Engine pipeline."""

from datetime import datetime
from typing import Any

from backend.database.supabase_client import get_supabase_client


class DatabaseQueries:
    """Repository for all Supabase data access."""

    def __init__(self, client=None):
        self.supabase = client or get_supabase_client()

    # ------------------------------------------------------------------
    # Users & organizations
    # ------------------------------------------------------------------

    def get_user(self, user_id: str) -> dict[str, Any] | None:
        response = (
            self.supabase.table("users").select("*").eq("id", user_id).limit(1).execute()
        )
        return response.data[0] if response.data else None

    def create_user(self, user: dict[str, Any]) -> dict[str, Any]:
        response = self.supabase.table("users").insert(user).execute()
        if not response.data:
            raise RuntimeError("Failed to create user")
        return response.data[0]

    def list_users(self, org_id: str | None = None) -> list[dict[str, Any]]:
        query = self.supabase.table("users").select("*")
        if org_id:
            query = query.eq("org_id", org_id)
        response = query.order("name").execute()
        return response.data or []

    def get_organization(self, org_id: str) -> dict[str, Any] | None:
        response = (
            self.supabase.table("organizations")
            .select("*")
            .eq("id", org_id)
            .limit(1)
            .execute()
        )
        return response.data[0] if response.data else None

    # ------------------------------------------------------------------
    # Hierarchy
    # ------------------------------------------------------------------

    def get_hierarchy_level(self, hierarchy_id: str) -> dict[str, Any] | None:
        response = (
            self.supabase.table("hierarchy_levels")
            .select("*")
            .eq("id", hierarchy_id)
            .limit(1)
            .execute()
        )
        return response.data[0] if response.data else None

    def get_hierarchy_levels(self, org_id: str) -> list[dict[str, Any]]:
        response = (
            self.supabase.table("hierarchy_levels")
            .select("*")
            .eq("org_id", org_id)
            .execute()
        )
        return response.data or []

    # ------------------------------------------------------------------
    # Knowledge nodes
    # ------------------------------------------------------------------

    def get_knowledge_nodes_by_org(self, org_id: str) -> list[dict[str, Any]]:
        response = (
            self.supabase.table("knowledge_nodes")
            .select("*")
            .eq("org_id", org_id)
            .execute()
        )
        return response.data or []

    def get_knowledge_nodes_by_hierarchy_ids(
        self,
        hierarchy_ids: list[str],
        org_id: str,
    ) -> list[dict[str, Any]]:
        if not hierarchy_ids:
            return []
        response = (
            self.supabase.table("knowledge_nodes")
            .select("*")
            .eq("org_id", org_id)
            .in_("hierarchy_level_id", hierarchy_ids)
            .execute()
        )
        return response.data or []

    def get_zone2_knowledge_nodes(self, org_id: str) -> list[dict[str, Any]]:
        response = (
            self.supabase.table("knowledge_nodes")
            .select("*")
            .eq("org_id", org_id)
            .eq("zone", 2)
            .execute()
        )
        return response.data or []

    def get_knowledge_nodes_by_ids(self, node_ids: list[str]) -> list[dict[str, Any]]:
        if not node_ids:
            return []
        response = (
            self.supabase.table("knowledge_nodes")
            .select("*")
            .in_("id", node_ids)
            .execute()
        )
        return response.data or []

    # ------------------------------------------------------------------
    # Edges
    # ------------------------------------------------------------------

    def get_all_edges(self) -> list[dict[str, Any]]:
        response = self.supabase.table("edges").select("*").execute()
        return response.data or []

    def get_edges_for_nodes(self, node_ids: list[str]) -> list[dict[str, Any]]:
        if not node_ids:
            return []
        outgoing = (
            self.supabase.table("edges")
            .select("*")
            .in_("source_id", node_ids)
            .execute()
        )
        incoming = (
            self.supabase.table("edges")
            .select("*")
            .in_("target_id", node_ids)
            .execute()
        )
        seen: set[str] = set()
        merged: list[dict[str, Any]] = []
        for edge in (outgoing.data or []) + (incoming.data or []):
            edge_id = edge.get("id")
            if edge_id and edge_id not in seen:
                seen.add(edge_id)
                merged.append(edge)
        return merged

    # ------------------------------------------------------------------
    # Legacy filter helpers (kept for compatibility)
    # ------------------------------------------------------------------

    def check_isolation(self, node_ids: list[str], org_id: str) -> list[dict[str, Any]]:
        if not node_ids:
            return []
        response = (
            self.supabase.table("knowledge_nodes")
            .select("*")
            .in_("id", node_ids)
            .eq("org_id", org_id)
            .execute()
        )
        return response.data or []

    def check_compliance(
        self,
        node_ids: list[str],
        compliance_clearance: list[str],
    ) -> list[dict[str, Any]]:
        nodes = self.get_knowledge_nodes_by_ids(node_ids)
        clearance = {tag.upper() for tag in compliance_clearance}
        filtered: list[dict[str, Any]] = []
        for node in nodes:
            node_tags = {tag.upper() for tag in (node.get("compliance_tags") or [])}
            if not node_tags or node_tags.issubset(clearance):
                filtered.append(node)
        return filtered

    def check_temporal(self, node_ids: list[str]) -> list[dict[str, Any]]:
        nodes = self.get_knowledge_nodes_by_ids(node_ids)
        now = datetime.utcnow()
        filtered: list[dict[str, Any]] = []
        for node in nodes:
            status = (node.get("status") or "ACTIVE").upper()
            if status in {"SUPERSEDED", "EXPIRED"}:
                continue
            valid_until = node.get("valid_until")
            if valid_until and status != "LEGAL_HOLD":
                valid_until_dt = datetime.fromisoformat(
                    str(valid_until).replace("Z", "+00:00")
                )
                if valid_until_dt.replace(tzinfo=None) < now:
                    continue
            filtered.append(node)
        return filtered
