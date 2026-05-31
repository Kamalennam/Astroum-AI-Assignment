"""Check organizations and knowledge_nodes columns."""
import os
from dotenv import load_dotenv
from supabase import create_client

load_dotenv()
client = create_client(os.getenv("SUPABASE_URL"), os.getenv("SUPABASE_KEY"))

for table, cols in [
    ("organizations", ["id", "name", "config", "created_at"]),
    ("edges", ["id", "source_id", "target_id", "edge_type", "org_id", "created_at"]),
    ("audit_log", ["id", "org_id", "node_id", "user_id", "action", "created_at", "details"]),
    ("knowledge_nodes", ["category", "tags", "permission_tags", "resource_type", "classification"]),
]:
    print(f"\n=== {table} ===")
    for c in cols:
        try:
            client.table(table).select(c).limit(1).execute()
            print(f"  OK: {c}")
        except Exception as e:
            print(f"  NO: {c}")
