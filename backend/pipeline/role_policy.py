"""Pipeline behavior derived from users.role + optional organizations.config (DB).

Nothing here is loaded from seed.sql. At runtime:
  - users.* columns drive identity, ceiling, compliance clearance
  - organizations.config may override thresholds (optional JSON in Supabase)
  - role semantics (HOD subtree, level_filter) follow the role enum
"""

from typing import Any

# Roles that walk downward from entry as well as upward (department heads).
_BFS_DESCENDANT_ROLES = frozenset({"HOD"})


def level_filter_for_role(role: str) -> str:
    """HOD reads levels at/above their ceiling (deeper in org); others read down to ceiling."""
    return "min_authority" if role.upper() == "HOD" else "max_depth"


def is_unrestricted_role(role: str, org_config: dict[str, Any]) -> bool:
    if role.upper() == "ADMIN":
        return True
    rules = (org_config.get("permission_rules") or {}).get(role.upper(), {})
    return bool(rules.get("unrestricted", False))


def resolve_role_rule(role: str, org_config: dict[str, Any]) -> dict[str, Any]:
    """
    Build effective rule map: role semantics + optional DB overrides.

    Admins can extend via Supabase without code deploy, e.g.:
      UPDATE organizations SET config = jsonb_set(
        config, '{permission_rules,VIEWER}',
        '{"deny_title_keywords": ["budget"]}'::jsonb, true);
    """
    role_upper = role.upper()
    rule: dict[str, Any] = {
        "level_filter": level_filter_for_role(role_upper),
        "unrestricted": is_unrestricted_role(role_upper, org_config),
    }
    overrides = (org_config.get("permission_rules") or {}).get(role_upper, {})
    if isinstance(overrides, dict):
        rule.update(overrides)
    return rule


def should_collect_descendants(role: str, org_config: dict[str, Any]) -> bool:
    bfs = org_config.get("bfs") or {}
    custom = bfs.get("collect_descendants_roles")
    if isinstance(custom, list):
        return role.upper() in {str(r).upper() for r in custom}
    return role.upper() in _BFS_DESCENDANT_ROLES
