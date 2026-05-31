"""Candidate set and pipeline output models"""
from pydantic import BaseModel
from typing import List, Dict, Optional

class CandidateNode(BaseModel):
    """A node in the final candidate set"""
    id: str
    type: str
    title: str
    content: str
    importance: float
    zone: int
    hierarchy_level: int
    department: Optional[str] = None
    distance_from_entry: int
    compression_hint: str  # FULL, COMPRESSED, CONSTRAINT_ONLY
    status: str = "ACTIVE"
    
    class Config:
        from_attributes = True

class PipelineTiming(BaseModel):
    """Pipeline execution timing"""
    permission_compile_ms: int
    bfs_ms: int
    zone2_inject_ms: int
    check1_isolation_ms: int
    check2_compliance_ms: int
    check3_permission_ms: int
    check4_temporal_ms: int
    check5_derivability_ms: int
    total_ms: int

class PipelineFunnel(BaseModel):
    """Filter funnel statistics"""
    total_nodes: int
    after_bfs: int
    after_zone2: int
    after_check1: int
    after_check2: int
    after_check3: int
    after_check4: int
    after_check5: int

class PipelineResponse(BaseModel):
    """Complete pipeline response"""
    user: str
    user_name: str
    role: str
    ceiling_level: int
    entry_point: str
    pipeline_timing: PipelineTiming
    funnel: PipelineFunnel
    candidate_set: List[CandidateNode]
    
    class Config:
        from_attributes = True

