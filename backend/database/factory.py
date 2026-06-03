"""Database repository factory — Supabase only (no in-memory fallback)."""

import logging
import os

from backend.config import PROJECT_ROOT
from backend.database.queries import DatabaseQueries

logger = logging.getLogger(__name__)


def _supabase_row_counts(queries: DatabaseQueries) -> dict[str, int]:
    counts: dict[str, int] = {}
    for table in ("users", "hierarchy_levels", "knowledge_nodes", "organizations"):
        try:
            result = (
                queries.supabase.table(table)
                .select("id", count="exact")
                .limit(1)
                .execute()
            )
            counts[table] = int(result.count or 0)
        except Exception as exc:
            logger.warning("Count failed for %s: %s", table, exc)
            counts[table] = -1
    return counts


def create_queries() -> DatabaseQueries:
    """
    Always use Supabase. All users, hierarchy, and nodes must exist in the database.
    Seed via Supabase SQL Editor (schema.sql, seed.sql, policies.sql) or
    `python backend/scripts/seed_database.py`.
    """
    queries = DatabaseQueries()
    counts = _supabase_row_counts(queries)
    logger.info("Supabase row counts: %s", counts)

    if counts.get("users", 0) == 0:
        logger.error(
            "No users in Supabase. Run schema.sql + seed.sql + policies.sql in SQL Editor, "
            "or: python backend/scripts/seed_database.py — project %s — env file %s",
            os.getenv("SUPABASE_URL", "?"),
            PROJECT_ROOT / ".env",
        )

    return queries
