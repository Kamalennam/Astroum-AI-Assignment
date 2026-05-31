"""User model"""
from pydantic import BaseModel
from typing import List, Optional

class User(BaseModel):
    id: str
    org_id: str
    name: str
    role: str  # ADMIN, HOD, EDITOR, VIEWER, QUALITY, AUDITOR
    department: Optional[str]
    ceiling_level: int  # 1-15
    write_ceiling: Optional[int] = None
    compliance_clearance: List[str] = []  # e.g., ['MNPI', 'PHI']
    status: str = "ACTIVE"

    class Config:
        from_attributes = True
