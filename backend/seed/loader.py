"""Parse supabase/seed.sql for tests and the seed_database CLI script only."""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any


def _parse_pg_array(value: str | list | None) -> list[str]:
    if value is None:
        return []
    if isinstance(value, list):
        return value
    value = str(value).strip().strip("'")
    if not value or value in ("NULL", "null", "{}"):
        return []
    if value.startswith("{") and value.endswith("}"):
        inner = value[1:-1].strip()
        if not inner:
            return []
        items: list[str] = []
        current: list[str] = []
        in_string = False
        for ch in inner:
            if ch == '"':
                in_string = not in_string
                continue
            if ch == "," and not in_string:
                item = "".join(current).strip()
                if item:
                    items.append(item)
                current = []
            else:
                current.append(ch)
        tail = "".join(current).strip()
        if tail:
            items.append(tail)
        return items
    return [value]


def _parse_value(raw: str) -> Any:
    raw = raw.strip()
    if raw == "NULL":
        return None
    if raw.startswith("'") and raw.endswith("'"):
        return raw[1:-1].replace("''", "'")
    if raw.startswith('"') and raw.endswith('"'):
        return raw[1:-1]
    if raw.startswith("{") or raw.startswith("'{"):
        return _parse_pg_array(raw)
    try:
        if "." in raw:
            return float(raw)
        return int(raw)
    except ValueError:
        return raw


def _split_tuple_values(tuple_body: str) -> list[str]:
    values: list[str] = []
    current: list[str] = []
    depth = 0
    in_string = False
    i = 0
    while i < len(tuple_body):
        ch = tuple_body[i]
        if ch == "'" and (i == 0 or tuple_body[i - 1] != "\\"):
            in_string = not in_string
            current.append(ch)
        elif not in_string:
            if ch == "{":
                depth += 1
                current.append(ch)
            elif ch == "}":
                depth -= 1
                current.append(ch)
            elif ch == "," and depth == 0:
                values.append("".join(current).strip())
                current = []
            else:
                current.append(ch)
        else:
            current.append(ch)
        i += 1
    if current:
        values.append("".join(current).strip())
    return values


def _parse_insert_block(table: str, block: str) -> list[dict[str, Any]]:
    columns_match = re.search(
        rf"INSERT\s+INTO\s+{table}\s*\(([^)]+)\)\s*VALUES",
        block,
        re.IGNORECASE | re.DOTALL,
    )
    if not columns_match:
        return []

    columns = [col.strip() for col in columns_match.group(1).split(",")]
    tuples = re.findall(r"\(([^()]*(?:\([^()]*\)[^()]*)*)\)", block.split("VALUES", 1)[1])
    rows: list[dict[str, Any]] = []
    for tuple_body in tuples:
        values = _split_tuple_values(tuple_body)
        if len(values) != len(columns):
            continue
        row = {col: _parse_value(val) for col, val in zip(columns, values)}
        if table == "organizations" and isinstance(row.get("config"), str):
            row["config"] = json.loads(row["config"])
        rows.append(row)
    return rows


def normalize_seed(data: dict[str, list[dict[str, Any]]]) -> dict[str, list[dict[str, Any]]]:
    """Coerce parsed SQL values into Python types used by the pipeline."""
    for org in data.get("organizations", []):
        config = org.get("config")
        if isinstance(config, str):
            org["config"] = json.loads(config)

    array_fields = {
        "users": ["compliance_clearance"],
        "hierarchy_levels": ["parent_ids"],
        "knowledge_nodes": ["compliance_tags"],
    }
    for table, fields in array_fields.items():
        for row in data.get(table, []):
            for field in fields:
                row[field] = _parse_pg_array(row.get(field))

    for edge in data.get("edges", []):
        if not edge.get("id"):
            edge["id"] = f"{edge.get('source_id')}-{edge.get('edge_type')}-{edge.get('target_id')}"

    return data


def load_seed_data(seed_path: Path | None = None) -> dict[str, list[dict[str, Any]]]:
    path = seed_path or Path(__file__).resolve().parents[2] / "supabase" / "seed.sql"
    content = path.read_text(encoding="utf-8")

    tables = [
        "organizations",
        "hierarchy_levels",
        "users",
        "knowledge_nodes",
        "edges",
    ]
    data: dict[str, list[dict[str, Any]]] = {table: [] for table in tables}

    for table in tables:
        pattern = rf"INSERT\s+INTO\s+{table}\s*\("
        for match in re.finditer(pattern, content, re.IGNORECASE):
            start = match.start()
            next_insert = re.search(
                r"\nINSERT\s+INTO\s+",
                content[start + 10 :],
                re.IGNORECASE,
            )
            end = start + 10 + next_insert.start() if next_insert else len(content)
            block = content[start:end]
            data[table].extend(_parse_insert_block(table, block))

    return normalize_seed(data)
