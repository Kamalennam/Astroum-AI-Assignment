"""Database repository factory with optional in-memory fallback."""

import logging
import os

from backend.database.queries import DatabaseQueries

logger = logging.getLogger(__name__)


def create_queries() -> DatabaseQueries:
    """
    Create the data repository.

    When Supabase is empty and PIPELINE_USE_MEMORY is enabled (default: true),
    falls back to in-memory seed data so local development works without
    running seed.sql first.
    """
    use_memory = os.getenv("PIPELINE_USE_MEMORY", "true").lower() in {"1", "true", "yes"}

    if not use_memory:
        return DatabaseQueries()

    try:
        queries = DatabaseQueries()
        result = queries.supabase.table("users").select("id", count="exact").limit(1).execute()
        if (result.count or 0) > 0:
            logger.info("Using Supabase database (%s users)", result.count)
            return queries
    except Exception as exc:
        logger.warning("Supabase unavailable (%s) — using in-memory seed data", exc)

    logger.warning(
        "Supabase has no users — using in-memory seed data. "
        "To use live DB: run supabase/policies.sql + supabase/seed.sql in Supabase SQL Editor, "
        "then set PIPELINE_USE_MEMORY=false"
    )
    from backend.tests.fixtures.in_memory_db import InMemoryDatabaseQueries

    return InMemoryDatabaseQueries()
