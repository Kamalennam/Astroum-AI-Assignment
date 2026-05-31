"""Temporary script to inspect Supabase schema."""
import json
import os
import sys

import httpx
from dotenv import load_dotenv

load_dotenv()

url = os.getenv("SUPABASE_URL")
key = os.getenv("SUPABASE_KEY")
headers = {"apikey": key, "Authorization": f"Bearer {key}"}

response = httpx.get(f"{url}/rest/v1/", headers=headers, timeout=30)
print("Status:", response.status_code)
if response.status_code != 200:
    print(response.text)
    sys.exit(1)

schema = response.json()
definitions = schema.get("definitions", {})
for table in [
    "users",
    "hierarchy_levels",
    "knowledge_nodes",
    "edges",
    "organizations",
    "audit_log",
]:
    if table not in definitions:
        print(f"\n=== {table} NOT FOUND ===")
        continue
    props = definitions[table].get("properties", {})
    print(f"\n=== {table} ===")
    for col, meta in props.items():
        col_type = meta.get("type", meta.get("format", "?"))
        print(f"  {col}: {col_type}")
