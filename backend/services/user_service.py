"""User profile service — all data from Supabase."""

from backend.database.queries import DatabaseQueries
from backend.models.user import User
from backend.schemas.user_request import UserCreateRequest


class UserService:
    def __init__(self, queries: DatabaseQueries):
        self.queries = queries

    def get_user(self, user_id: str) -> User | None:
        data = self.queries.get_user(user_id)
        return User(**data) if data else None

    def list_all_users(self, org_id: str | None = None) -> list[User]:
        rows = self.queries.list_users(org_id)
        return [User(**row) for row in rows]

    def create_user(self, payload: UserCreateRequest) -> User:
        if self.queries.get_user(payload.id):
            raise ValueError(f"User {payload.id} already exists")
        org = self.queries.get_organization(payload.org_id)
        if not org:
            raise ValueError(f"Organization {payload.org_id} not found")

        row = payload.model_dump()
        created = self.queries.create_user(row)
        return User(**created)
