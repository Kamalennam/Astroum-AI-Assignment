"""User API request schemas."""

from pydantic import BaseModel, Field


class UserCreateRequest(BaseModel):
    """Add a user dynamically — pipeline uses profile fields only (no hardcoded roles)."""

    id: str = Field(..., min_length=1, max_length=64)
    org_id: str = Field(..., min_length=1)
    name: str = Field(..., min_length=1)
    role: str = Field(..., description="ADMIN, HOD, EDITOR, VIEWER, QUALITY, AUDITOR")
    department: str = Field(..., min_length=1)
    ceiling_level: int = Field(..., ge=1, le=15)
    write_ceiling: int | None = Field(default=None, ge=1, le=15)
    compliance_clearance: list[str] = Field(default_factory=list)
    status: str = Field(default="ACTIVE")
