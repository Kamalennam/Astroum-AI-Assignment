"""Seed Supabase from supabase/seed.sql data via the REST API."""

from __future__ import annotations

import os
import sys
from pathlib import Path

from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

load_dotenv(ROOT / ".env")
load_dotenv(ROOT / ".env.example", override=False)  # optional SERVICE_ROLE_KEY

from backend.seed.loader import load_seed_data  # noqa: E402
from supabase import create_client  # noqa: E402


def get_client():
    url = os.getenv("SUPABASE_URL")
    key = os.getenv("SUPABASE_SERVICE_ROLE_KEY") or os.getenv("SUPABASE_KEY")
    if not url or not key:
        raise RuntimeError("Set SUPABASE_URL and SUPABASE_KEY in .env")
    return create_client(url, key)


def seed_table(client, table: str, rows: list[dict], batch_size: int = 50) -> int:
    if not rows:
        return 0
    inserted = 0
    for i in range(0, len(rows), batch_size):
        batch = rows[i : i + batch_size]
        client.table(table).upsert(batch).execute()
        inserted += len(batch)
    return inserted


def main() -> None:
    print("Loading seed data from supabase/seed.sql ...")
    data = load_seed_data()

    client = get_client()
    if not os.getenv("SUPABASE_SERVICE_ROLE_KEY"):
        print(
            "\nWARNING: SUPABASE_SERVICE_ROLE_KEY not set. "
            "Publishable/anon keys are blocked by RLS on INSERT.\n"
            "Either add service role key to .env, OR run seed.sql in Supabase SQL Editor.\n"
        )

    order = [
        "organizations",
        "hierarchy_levels",
        "users",
        "knowledge_nodes",
        "edges",
    ]

    for table in order:
        try:
            count = seed_table(client, table, data.get(table, []))
            print(f"  {table}: {count} rows")
        except Exception as exc:
            print(f"\nFAILED on {table}: {exc}")
            print(
                "\nFix: Supabase Dashboard → SQL Editor → run in order:\n"
                "  1) supabase/schema.sql\n"
                "  2) supabase/seed.sql\n"
                "  3) supabase/policies.sql\n"
                "\nOr set SUPABASE_SERVICE_ROLE_KEY in .env and re-run this script."
            )
            raise SystemExit(1) from exc

    # Verify
    users = client.table("users").select("id").execute()
    print(f"\nDone. Users in database: {len(users.data or [])}")
    if users.data:
        print("Sample IDs:", [u["id"] for u in users.data[:5]])


if __name__ == "__main__":
    main()
