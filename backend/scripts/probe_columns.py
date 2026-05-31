"""Probe Supabase table columns via insert errors."""
import os
from dotenv import load_dotenv
from supabase import create_client

load_dotenv()
client = create_client(os.getenv("SUPABASE_URL"), os.getenv("SUPABASE_KEY"))

TABLES = [
    "organizations",
    "hierarchy_levels",
    "knowledge_nodes",
    "edges",
    "users",
    "audit_log",
]

CANDIDATE_KEYS = [
    "id",
    "name",
    "user_id",
    "org_id",
    "organization_id",
    "node_id",
    "level_id",
    "hierarchy_level_id",
    "role",
    "department",
    "entry_point",
    "ceiling_level",
    "compliance_clearance",
    "zone",
    "importance",
    "compliance_tags",
    "status",
    "derivability_score",
    "valid_until",
    "config",
    "source_id",
    "target_id",
    "edge_type",
    "relationship_type",
    "parent_id",
    "parents",
    "title",
    "content",
    "access_level",
    "permission_level",
    "node_type",
    "category",
]

for table in TABLES:
    print(f"\n=== {table} ===")
    found = []
    for key in CANDIDATE_KEYS:
        try:
            client.table(table).insert({key: "probe"}).execute()
            found.append(key)
            print(f"  ACCEPTED (unexpected): {key}")
        except Exception as e:
            msg = str(e)
            if "Could not find" in msg and "column" in msg:
                continue
            if "invalid input syntax" in msg.lower() or "violates" in msg.lower():
                found.append(key)
                print(f"  EXISTS (type mismatch): {key} -> {msg[:120]}")
            elif "null value" in msg.lower():
                found.append(key)
                print(f"  EXISTS (not null): {key}")
            elif "duplicate key" in msg.lower():
                found.append(key)
                print(f"  EXISTS (duplicate): {key}")
            else:
                print(f"  {key}: {msg[:150]}")
