"""Supabase client factory."""

import logging
import os
from functools import lru_cache

import backend.config  # noqa: F401 — loads PROJECT_ROOT/.env
from supabase import Client, create_client

logger = logging.getLogger(__name__)


def _resolve_supabase_key() -> tuple[str, str]:
    """
    Return (api_key, key_mode).

    Default: SUPABASE_KEY (publishable) — requires policies.sql for SELECT.
    Optional: SUPABASE_USE_SERVICE_ROLE=true uses SUPABASE_SERVICE_ROLE_KEY
    (secret) for local dev when RLS policies are not applied yet.
    """
    publishable = (os.getenv("SUPABASE_KEY") or "").strip()
    service_role = (os.getenv("SUPABASE_SERVICE_ROLE_KEY") or "").strip()
    use_service = os.getenv("SUPABASE_USE_SERVICE_ROLE", "false").lower() in {
        "1",
        "true",
        "yes",
    }

    if use_service and service_role:
        logger.warning(
            "Using SUPABASE_SERVICE_ROLE_KEY (bypasses RLS). "
            "For assessment demo, prefer publishable key + policies.sql."
        )
        return service_role, "service_role"

    if use_service and not service_role:
        logger.error(
            "SUPABASE_USE_SERVICE_ROLE=true but SUPABASE_SERVICE_ROLE_KEY is empty. "
            "Add secret key from Supabase Dashboard -> API Keys to .env, or set "
            "SUPABASE_USE_SERVICE_ROLE=false and run supabase/fix_api_access.sql"
        )

    if publishable:
        return publishable, "publishable"

    if service_role:
        logger.warning("SUPABASE_KEY missing; falling back to service role key.")
        return service_role, "service_role"

    return "", "none"


@lru_cache(maxsize=1)
def get_supabase_client() -> Client:
    url = (os.getenv("SUPABASE_URL") or "").strip()
    key, mode = _resolve_supabase_key()
    if not url or not key:
        raise RuntimeError(
            "Set SUPABASE_URL and SUPABASE_KEY in D:\\Astroum\\.env "
            "(publishable key from Supabase Dashboard -> API Keys)"
        )
    logger.debug("Supabase client mode: %s", mode)
    return create_client(url, key)


def get_key_mode() -> str:
    """Expose which key type is active (for /health diagnostics)."""
    return _resolve_supabase_key()[1]
