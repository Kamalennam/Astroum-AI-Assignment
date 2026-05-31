"""User profile service."""

from backend.database.queries import DatabaseQueries
from backend.database.supabase_client import get_supabase_client
from backend.models.user import User


class UserService:
    def __init__(self, queries: DatabaseQueries | None = None):
        self.queries = queries or DatabaseQueries(get_supabase_client())

    def get_user(self, user_id: str) -> User | None:
        data = self.queries.get_user(user_id)
        return User(**data) if data else None

    def list_all_users(self) -> list[User]:
        if hasattr(self.queries, "_seed"):
            return [User(**row) for row in self.queries._seed.get("users", [])]
        response = self.queries.supabase.table("users").select("*").execute()
        return [User(**row) for row in (response.data or [])]
