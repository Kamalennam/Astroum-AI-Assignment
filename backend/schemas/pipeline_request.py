"""Pipeline request schema."""

from pydantic import BaseModel, Field


class PipelineRunRequest(BaseModel):
    user_id: str = Field(..., examples=["U-PRIYA"])
