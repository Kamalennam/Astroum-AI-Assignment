"""Exhaustive users column probe."""
import os
from dotenv import load_dotenv
from supabase import create_client

load_dotenv()
client = create_client(os.getenv("SUPABASE_URL"), os.getenv("SUPABASE_KEY"))

keys = [
    "hierarchy_level",
    "entry_point",
    "entry_level",
    "assigned_hierarchy_level",
    "primary_level",
    "home_level",
    "base_level",
    "start_level",
    "hierarchy_node",
    "hierarchy_node_id",
    "position",
    "job_title",
    "title",
    "location",
    "unit",
    "team",
    "specialty",
    "sub_department",
    "clearance_level",
    "access_level",
    "updated_at",
    "metadata",
    "config",
    "attributes",
    "profile",
]

print("=== users ===")
for key in keys:
    try:
        client.table("users").insert({key: "probe"}).execute()
        print(f"  ACCEPTED: {key}")
    except Exception as e:
        msg = str(e)
        if "Could not find" in msg and "column" in msg:
            continue
        print(f"  EXISTS: {key}")

print("\n=== hierarchy_levels all known + more ===")
hl = [
    "level_name",
    "level_code",
    "code",
    "short_code",
    "path",
    "depth",
    "sort_order",
    "metadata",
    "config",
    "updated_at",
    "status",
    "description",
]
for key in hl:
    try:
        client.table("hierarchy_levels").insert({key: "probe"}).execute()
        print(f"  ACCEPTED: {key}")
    except Exception as e:
        msg = str(e)
        if "Could not find" in msg and "column" in msg:
            continue
        print(f"  EXISTS: {key}")

print("\n=== knowledge_nodes permission fields ===")
kn = [
    "required_role",
    "allowed_roles",
    "min_role",
    "min_ceiling_level",
    "max_ceiling_level",
    "access_level",
    "permission_class",
    "resource_class",
    "node_class",
    "classification",
    "sensitivity_level",
    "metadata",
    "config",
    "updated_at",
]
for key in kn:
    try:
        client.table("knowledge_nodes").insert({key: "probe"}).execute()
        print(f"  ACCEPTED: {key}")
    except Exception as e:
        msg = str(e)
        if "Could not find" in msg and "column" in msg:
            continue
        print(f"  EXISTS: {key}")
