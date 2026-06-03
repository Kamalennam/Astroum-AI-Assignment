"""Compile user permissions into a data-driven permission context."""

from dataclasses import dataclass, field
from typing import Any

from backend.models.user import User
from backend.pipeline.role_policy import resolve_role_rule


@dataclass(frozen=True)
class PermissionContext:
    user_id: str
    role: str
    department: str | None
    ceiling_level: int
    compliance_clearance: frozenset[str]
    org_id: str
    org_config: dict[str, Any] = field(default_factory=dict)

    @property
    def permission_rules(self) -> dict[str, Any]:
        return self.org_config.get("permission_rules", {})

    @property
    def role_rule(self) -> dict[str, Any]:
        return resolve_role_rule(self.role, self.org_config)

    @property
    def deny_title_keywords(self) -> list[str]:
        return [kw.lower() for kw in self.role_rule.get("deny_title_keywords", [])]

    @property
    def deny_types(self) -> set[str]:
        return {t.upper() for t in self.role_rule.get("deny_types", [])}

    @property
    def unrestricted(self) -> bool:
        return bool(self.role_rule.get("unrestricted", False))


class PermissionCompiler:
    """Builds a permission context from user profile and organization config."""

    @staticmethod
    def compile(user: User, org_config: dict[str, Any] | None = None) -> PermissionContext:
        config = org_config or {}
        return PermissionContext(
            user_id=user.id,
            role=user.role.upper(),
            department=user.department,
            ceiling_level=user.ceiling_level,
            compliance_clearance=frozenset(
                tag.upper() for tag in (user.compliance_clearance or [])
            ),
            org_id=user.org_id,
            org_config=config,
        )

    @staticmethod
    def can_access_hierarchy(
        permissions: PermissionContext,
        level_number: int | None,
    ) -> bool:
        """
        Level access follows users.role (see role_policy.level_filter_for_role).

        Optional organizations.config.permission_rules may override level_filter.
        """
        if permissions.unrestricted:
            return True
        if level_number is None:
            return True
        level_filter = permissions.role_rule.get("level_filter")
        if level_filter == "min_authority":
            return level_number >= permissions.ceiling_level
        return level_number <= permissions.ceiling_level

    @staticmethod
    def can_access_node(
        permissions: PermissionContext,
        title: str,
        node_type: str,
    ) -> bool:
        """Rule-driven node access from org.config permission_rules."""
        if permissions.unrestricted:
            return True
        title_lower = title.lower()
        if any(kw in title_lower for kw in permissions.deny_title_keywords):
            return False
        if node_type.upper() in permissions.deny_types:
            return False
        return True
