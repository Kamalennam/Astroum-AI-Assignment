"""Final schema verification."""
import os
from dotenv import load_dotenv
from supabase import create_client

load_dotenv()
client = create_client(os.getenv("SUPABASE_URL"), os.getenv("SUPABASE_KEY"))

tables = {
    "users": ["id", "name", "org_id", "role", "department", "ceiling_level", "compliance_clearance", "status", "created_at"],
    "hierarchy_levels": ["id", "org_id", "department", "zone", "level_number", "parent_ids", "level_name", "created_at"],
    "knowledge_nodes": ["id", "org_id", "hierarchy_level_id", "department", "zone", "type", "importance", "compliance_tags", "status", "derivability_score", "valid_until", "title", "content", "created_at"],
    "organizations": ["id", "name", "config", "created_at"],
    "edges": ["id", "source_id", "target_id", "edge_type", "created_at"],
    "audit_log": ["id", "org_id", "node_id", "action"],
}

for table, cols in tables.items():
    ok = []
    for c in cols:
        try:
            client.table(table).select(c).limit(1).execute()
            ok.append(c)
        except Exception:
            pass
    print(f"{table}: {ok}")
