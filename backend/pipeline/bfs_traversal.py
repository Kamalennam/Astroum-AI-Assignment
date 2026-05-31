"""Upward BFS traversal on the hierarchy DAG."""

from collections import deque

from backend.database.queries import DatabaseQueries


class BFSTraversal:
    """Traverses the hierarchy DAG upward from the entry point."""

    def __init__(self, queries: DatabaseQueries):
        self.queries = queries

    def traverse(self, entry_point_id: str, org_id: str) -> dict[str, int]:
        """
        Return hierarchy node IDs mapped to distance from entry.

        Uses a queue, visited set, and supports multi-parent upward traversal.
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

            hierarchy_node = self.queries.get_hierarchy_level(node_id)
            if not hierarchy_node:
                continue

            for parent_id in hierarchy_node.get("parent_ids") or []:
                if parent_id not in visited:
                    queue.append((parent_id, distance + 1))

        return distances
