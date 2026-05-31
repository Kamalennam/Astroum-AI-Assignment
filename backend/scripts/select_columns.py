"""Select specific columns to discover schema."""
import os
from dotenv import load_dotenv
from supabase import create_client

load_dotenv()
client = create_client(os.getenv("SUPABASE_URL"), os.getenv("SUPABASE_KEY"))

def try_select(table, cols):
    col_str = ",".join(cols)
    try:
        r = client.table(table).select(col_str).limit(1).execute()
        print(f"OK {table}: {cols}")
        return True
    except Exception as e:
        print(f"FAIL {table} {cols}: {e}")
        return False

for table in ["users", "hierarchy_levels", "knowledge_nodes", "organizations", "edges"]:
    try:
        r = client.table(table).select("*").limit(1).execute()
        if r.data:
            print(f"{table} sample keys: {list(r.data[0].keys())}")
        else:
            print(f"{table}: empty, trying columns individually")
    except Exception as e:
        print(f"{table} error: {e}")

# users columns one by one
user_cols = [
    "id", "name", "org_id", "role", "department", "ceiling_level",
    "compliance_clearance", "status", "created_at", "hierarchy_level_id",
    "entry_point", "hierarchy_level", "metadata", "updated_at",
]
print("\nUsers column check:")
for c in user_cols:
    try_select("users", [c])

hl_cols = [
    "id", "org_id", "department", "zone", "level_number", "parent_ids",
    "level_name", "created_at", "level_code", "metadata",
]
print("\nHierarchy columns:")
for c in hl_cols:
    try_select("hierarchy_levels", [c])

kn_cols = [
    "id", "org_id", "hierarchy_level_id", "department", "zone", "importance",
    "compliance_tags", "status", "derivability_score", "valid_until",
    "title", "content", "created_at", "required_role", "min_ceiling_level",
    "access_level", "metadata", "node_type", "permission_class",
]
print("\nKnowledge node columns:")
for c in kn_cols:
    try_select("knowledge_nodes", [c])
