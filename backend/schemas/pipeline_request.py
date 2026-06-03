"""Pipeline request schema."""

from pydantic import BaseModel, Field


class PipelineRunRequest(BaseModel):
    user_id: str = Field(..., description="User id from GET /users")
    include_zone2: bool = Field(
        default=True,
        description="When false, skip Zone 2 global injection (demo scenario 4).",
    )
