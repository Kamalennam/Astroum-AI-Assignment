"""List all accessible Supabase tables."""
import os
import httpx
from dotenv import load_dotenv

load_dotenv()
url = os.getenv("SUPABASE_URL")
key = os.getenv("SUPABASE_KEY")

# Try common table names
candidates = [
    "organizations", "hierarchy_levels", "knowledge_nodes", "edges", "users",
    "audit_log", "user_hierarchy", "user_levels", "permissions", "role_permissions",
    "access_rules", "permission_rules", "hierarchy_edges", "node_permissions",
    "organization_config", "compliance_rules",
]

headers = {"apikey": key, "Authorization": f"Bearer {key}"}
for t in candidates:
    r = httpx.get(f"{url}/rest/v1/{t}?select=id&limit=1", headers=headers, timeout=15)
    print(f"{t}: {r.status_code} {r.text[:80]}")
