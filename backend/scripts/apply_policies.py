"""Print policies.sql and verify RLS read access for publishable key."""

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


def main() -> None:
    url = os.getenv("SUPABASE_URL")
    pub = os.getenv("SUPABASE_KEY")
    if not url or not pub:
        raise SystemExit("Set SUPABASE_URL and SUPABASE_KEY in .env")

    client = create_client(url, pub)
    users = client.table("users").select("id", count="exact").limit(1).execute()
    count = int(users.count or 0)

    if count > 0:
        print(f"OK: publishable key can read users ({count} rows).")
        return

    policies_path = ROOT / "supabase" / "policies.sql"
    print("BLOCKED: publishable key sees 0 users (RLS policies missing).")
    print("\nData may already be seeded; run this file in Supabase SQL Editor:\n")
    print(f"  {policies_path}\n")
    print("Steps:")
    print("  1. Supabase Dashboard -> SQL -> New query")
    print("  2. Paste entire policies.sql -> Run")
    print("  3. Restart backend → check http://localhost:8000/health")
    raise SystemExit(1)


if __name__ == "__main__":
    main()
