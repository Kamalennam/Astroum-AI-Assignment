"""Diagnose Supabase connectivity and RLS (no secrets printed)."""

from __future__ import annotations

import os
import sys
from pathlib import Path

from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

load_dotenv(ROOT / ".env")
load_dotenv(ROOT / ".env.example", override=False)

from supabase import create_client  # noqa: E402


def count(client, table: str) -> int:
    result = client.table(table).select("id", count="exact").limit(1).execute()
    return int(result.count or 0)


def main() -> None:
    url = os.getenv("SUPABASE_URL")
    pub = (os.getenv("SUPABASE_KEY") or "").strip()
    svc = (os.getenv("SUPABASE_SERVICE_ROLE_KEY") or "").strip()

    print("=== Supabase diagnose ===\n")
    print(f"URL set: {bool(url)}")
    print(f"Publishable key set: {bool(pub)}")
    print(f"Secret key set: {bool(svc)}")

    if not url or not pub:
        print("\nFAIL: Add SUPABASE_URL and SUPABASE_KEY (publishable) to .env")
        raise SystemExit(1)

    pub_client = create_client(url, pub)
    pub_users = count(pub_client, "users")
    print(f"\nPublishable key -> users visible: {pub_users}")

    if svc:
        svc_client = create_client(url, svc)
        svc_users = count(svc_client, "users")
        print(f"Secret key       -> users visible: {svc_users}")

        if svc_users > 0 and pub_users == 0:
            print(
                "\nDIAGNOSIS: Data exists but RLS blocks publishable key.\n"
                "FIX A (recommended): Run supabase/policies.sql in SQL Editor.\n"
                "FIX B (local only): Add to .env:\n"
                "  SUPABASE_USE_SERVICE_ROLE=true\n"
                "  (keep SUPABASE_SERVICE_ROLE_KEY set to astroum_secret_key)"
            )
            raise SystemExit(1)

    if pub_users > 0:
        print("\nOK: App can read database with publishable key.")
        return

    if not svc:
        print(
            "\nFAIL: 0 users with publishable key. Add SUPABASE_SERVICE_ROLE_KEY "
            "to .env to test if data exists, or run seed.sql + policies.sql."
        )
        raise SystemExit(1)

    print("\nFAIL: No users visible with either key. Re-run seed.sql in SQL Editor.")
    raise SystemExit(1)


if __name__ == "__main__":
    main()
