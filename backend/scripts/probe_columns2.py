"""Extended column probe for Supabase tables."""
import os
from dotenv import load_dotenv
from supabase import create_client

load_dotenv()
client = create_client(os.getenv("SUPABASE_URL"), os.getenv("SUPABASE_KEY"))

EXTRA_KEYS = [
    "entry_point",
    "hierarchy_entry_point",
    "hierarchy_level",
    "level",
    "level_number",
    "parent_ids",
    "parents",
    "parent_id",
    "child_id",
    "label",
    "description",
    "access_level",
    "permission_level",
    "required_role",
    "required_ceiling",
    "min_ceiling_level",
    "max_ceiling_level",
    "node_type",
    "category",
    "tags",
    "metadata",
    "created_at",
    "updated_at",
    "user_name",
    "email",
    "action",
    "event_type",
    "details",
    "candidate_limit",
    "derivability_threshold",
]

TABLES = ["hierarchy_levels", "users", "knowledge_nodes", "organizations", "edges"]

for table in TABLES:
    print(f"\n=== {table} ===")
    for key in EXTRA_KEYS:
        try:
            client.table(table).insert({key: "probe"}).execute()
            print(f"  ACCEPTED: {key}")
        except Exception as e:
            msg = str(e)
            if "Could not find" in msg and "column" in msg:
                continue
            if any(
                x in msg.lower()
                for x in [
                    "invalid input",
                    "malformed",
                    "violates",
                    "null value",
                    "duplicate",
                ]
            ):
                print(f"  EXISTS: {key}")
