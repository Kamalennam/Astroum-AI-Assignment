"""Resolve a user's hierarchy entry point dynamically from in-memory org cache."""

from backend.models.user import User
from backend.pipeline.org_cache import OrgPipelineCache


def _department_matches(
    level_department: str | None,
    user_department: str | None,
    org_wide: frozenset[str],
) -> bool:
    if level_department is None:
        return (user_department or "").lower() in org_wide or user_department is None
    if user_department is None:
        return False
    return level_department.strip().lower() == user_department.strip().lower()


class EntryPointResolver:
    """Maps a user to their DAG entry point using preloaded hierarchy data."""

    def resolve(self, user: User, cache: OrgPipelineCache) -> str:
        org_levels = cache.hierarchy_levels
        if not org_levels:
            raise ValueError(
                f"No hierarchy levels for organization {user.org_id}. "
                "Add hierarchy_levels rows in Supabase for this department."
            )

        org_wide = cache.org_wide_departments(user.department)

        exact = [
            level
            for level in org_levels
            if level["level_number"] == user.ceiling_level
            and _department_matches(
                level.get("department"), user.department, org_wide
            )
        ]
        if exact:
            exact.sort(key=lambda level: level["id"])
            return exact[0]["id"]

        dept_levels = [
            level
            for level in org_levels
            if _department_matches(
                level.get("department"), user.department, org_wide
            )
        ]
        if dept_levels:
            dept_levels.sort(
                key=lambda level: (
                    abs(level["level_number"] - user.ceiling_level),
                    -level["level_number"],
                )
            )
            return dept_levels[0]["id"]

        org_wide_levels = [
            level for level in org_levels if level.get("department") is None
        ]
        if org_wide_levels:
            org_wide_levels.sort(
                key=lambda level: (
                    abs(level["level_number"] - user.ceiling_level),
                    level["level_number"],
                )
            )
            return org_wide_levels[0]["id"]

        org_levels.sort(key=lambda level: level["level_number"])
        return org_levels[0]["id"]
