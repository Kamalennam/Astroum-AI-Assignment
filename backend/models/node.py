"""Knowledge Node and related models"""
from pydantic import BaseModel
from typing import List, Optional

class HierarchyLevel(BaseModel):
    id: str
    org_id: str
    level_number: int
    level_name: str
    department: Optional[str] = None
    parent_ids: List[str] = []
    zone: int = 1
    created_at: Optional[str] = None

    class Config:
        from_attributes = True

class KnowledgeNode(BaseModel):
    id: str
    org_id: str
    hierarchy_level_id: str
    type: str  # CONSTRAINT, DECISION, ANTI_PATTERN, FACT
    title: str
    content: str
    importance: float  # 0.0-1.0
    zone: int  # 1, 2, or 3
    status: str = "ACTIVE"  # ACTIVE, SUPERSEDED, EXPIRED, LEGAL_HOLD
    derivability_score: float = 0.0  # 0.0-1.0
    compliance_tags: List[str] = []
    valid_until: Optional[str] = None
    superseded_by: Optional[str] = None
    department: Optional[str] = None
    created_by: Optional[str] = None
    created_at: Optional[str] = None

    class Config:
        from_attributes = True

class Edge(BaseModel):
    id: str
    source_id: str
    target_id: str
    edge_type: str  # SUPPORTS, CONTRADICTS, SUPERSEDES, DERIVED_FROM, REQUIRES
    confidence: float = 1.0
    created_at: Optional[str] = None

    class Config:
        from_attributes = True

class Organization(BaseModel):
    id: str
    name: str
    segment: str
    config: dict = {}
    created_at: Optional[str] = None

    class Config:
        from_attributes = True
