"""Probe users and hierarchy_levels columns."""
import os
from dotenv import load_dotenv
from supabase import create_client

load_dotenv()
client = create_client(os.getenv("SUPABASE_URL"), os.getenv("SUPABASE_KEY"))

USER_KEYS = [
    "hierarchy_level_id",
    "entry_point_id",
    "hierarchy_id",
    "assigned_level",
    "primary_hierarchy_level",
    "level_id",
    "hierarchy_entry",
    "display_name",
    "full_name",
    "username",
]

HL_KEYS = [
    "name",
    "code",
    "title",
    "slug",
    "hierarchy_code",
    "level_name",
    "is_entry",
]

for table, keys in [("users", USER_KEYS), ("hierarchy_levels", HL_KEYS)]:
    print(f"\n=== {table} ===")
    for key in keys:
        try:
            client.table(table).insert({key: "probe"}).execute()
            print(f"  ACCEPTED: {key}")
        except Exception as e:
            msg = str(e)
            if "Could not find" in msg and "column" in msg:
                continue
            print(f"  EXISTS: {key}")

KN_KEYS = [
    "required_role",
    "min_ceiling_level",
    "access_roles",
    "permission_tags",
    "sensitivity",
    "is_admin_only",
    "is_budget",
    "resource_type",
]
print("\n=== knowledge_nodes extra ===")
for key in KN_KEYS:
    try:
        client.table("knowledge_nodes").insert({key: "probe"}).execute()
        print(f"  ACCEPTED: {key}")
    except Exception as e:
        msg = str(e)
        if "Could not find" in msg and "column" in msg:
            continue
        print(f"  EXISTS: {key}")

ORG_KEYS = ["derivability_threshold", "candidate_limit", "settings"]
print("\n=== organizations extra ===")
for key in ORG_KEYS:
    try:
        client.table("organizations").insert({key: "probe"}).execute()
        print(f"  ACCEPTED: {key}")
    except Exception as e:
        msg = str(e)
        if "Could not find" in msg and "column" in msg:
            continue
        print(f"  EXISTS: {key}")
