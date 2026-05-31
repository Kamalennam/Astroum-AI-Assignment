"""Brute force discover knowledge_nodes columns."""
import os
from dotenv import load_dotenv
from supabase import create_client

load_dotenv()
client = create_client(os.getenv("SUPABASE_URL"), os.getenv("SUPABASE_KEY"))

words = [
    "required", "allowed", "min", "max", "role", "permission", "access", "class",
    "type", "category", "tag", "resource", "sensitivity", "admin", "budget", "vendor",
    "level", "hierarchy", "zone", "immutable", "legal", "derived", "score", "threshold",
]
found = []
for w in words:
    for suffix in ["", "_level", "_class", "_type", "_tags", "_roles", "_name"]:
        col = w + suffix if suffix else w
        try:
            client.table("knowledge_nodes").select(col).limit(1).execute()
            found.append(col)
            print(f"FOUND: {col}")
        except Exception:
            pass

print("\nAll found:", found)
