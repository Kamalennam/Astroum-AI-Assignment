"""Resolve a user's hierarchy entry point dynamically."""

from backend.database.queries import DatabaseQueries
from backend.models.user import User


def _department_matches(level_department: str | None, user_department: str | None) -> bool:
    if level_department is None:
        org_wide = {"admin", "organization", "org", "enterprise", "corporate", None}
        return (user_department or "").lower() in org_wide or user_department is None
    if user_department is None:
        return False
    return level_department.strip().lower() == user_department.strip().lower()


class EntryPointResolver:
    """Maps a user to their DAG entry point using org hierarchy data."""

    def __init__(self, queries: DatabaseQueries):
        self.queries = queries

    def resolve(self, user: User) -> str:
        org_levels = self.queries.get_hierarchy_levels(user.org_id)
        if not org_levels:
            raise ValueError(f"No hierarchy levels for organization {user.org_id}")

        exact = [
            level
            for level in org_levels
            if level["level_number"] == user.ceiling_level
            and _department_matches(level.get("department"), user.department)
        ]
        if exact:
            exact.sort(key=lambda level: level["id"])
            return exact[0]["id"]

        dept_levels = [
            level
            for level in org_levels
            if _department_matches(level.get("department"), user.department)
        ]
        if dept_levels:
            dept_levels.sort(
                key=lambda level: (
                    abs(level["level_number"] - user.ceiling_level),
                    -level["level_number"],
                )
            )
            return dept_levels[0]["id"]

        org_wide = [
            level
            for level in org_levels
            if level.get("department") is None
        ]
        if org_wide:
            org_wide.sort(
                key=lambda level: (
                    abs(level["level_number"] - user.ceiling_level),
                    level["level_number"],
                )
            )
            return org_wide[0]["id"]

        org_levels.sort(key=lambda level: level["level_number"])
        return org_levels[0]["id"]
