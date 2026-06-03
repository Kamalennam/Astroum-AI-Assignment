"""Upward BFS traversal on the hierarchy DAG (in-memory, zero per-node DB calls)."""

from collections import deque

from typing import Any


class BFSTraversal:
    """Traverses the hierarchy DAG upward from the entry point."""

    def traverse(
        self,
        entry_point_id: str,
        hierarchy_by_id: dict[str, dict[str, Any]],
        *,
        include_descendants: bool = False,
        children_by_parent: dict[str, list[str]] | None = None,
    ) -> dict[str, int]:
        """
        Return hierarchy node IDs mapped to distance from entry.

        Upward walk uses a queue + visited set (multi-parent safe, cycle safe).
        Optional downward walk collects department subtree for HOD-style entry
        points that sit above ward-level leaves.
        """
        distances: dict[str, int] = {}
        visited: set[str] = set()
        queue: deque[tuple[str, int]] = deque([(entry_point_id, 0)])

        while queue:
            node_id, distance = queue.popleft()
            if node_id in visited:
                continue
            visited.add(node_id)
            distances[node_id] = distance

            hierarchy_node = hierarchy_by_id.get(node_id)
            if not hierarchy_node:
                continue

            for parent_id in hierarchy_node.get("parent_ids") or []:
                if parent_id not in visited:
                    queue.append((parent_id, distance + 1))

        if include_descendants and children_by_parent:
            down_queue: deque[tuple[str, int]] = deque(
                [(entry_point_id, distances.get(entry_point_id, 0))]
            )
            while down_queue:
                node_id, distance = down_queue.popleft()
                for child_id in children_by_parent.get(node_id, []):
                    if child_id in visited:
                        continue
                    visited.add(child_id)
                    child_distance = distance + 1
                    if (
                        child_id not in distances
                        or child_distance < distances[child_id]
                    ):
                        distances[child_id] = child_distance
                    down_queue.append((child_id, child_distance))

        return distances
