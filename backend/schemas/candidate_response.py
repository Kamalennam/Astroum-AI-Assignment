"""Pipeline API response schemas — matches assessment format."""

from pydantic import BaseModel, Field


class EdgeResponse(BaseModel):
    edge_type: str
    peer_id: str
    direction: str


class CandidateNodeResponse(BaseModel):
    id: str
    title: str
    content: str
    importance: float
    zone: int
    type: str
    status: str
    hierarchy_level_id: str | None
    distance_from_entry: int | None
    compliance_tags: list[str] = Field(default_factory=list)
    derivability_score: float = 0.0
    immutable: bool = False
    edges: list[EdgeResponse] = Field(default_factory=list)


class PipelineTimingResponse(BaseModel):
    permission_compile_ms: float
    bfs_ms: float
    zone2_inject_ms: float
    check1_ms: float
    check2_ms: float
    check3_ms: float
    check4_ms: float
    check5_ms: float
    total_ms: float


class PipelineFunnelResponse(BaseModel):
    after_bfs: int
    after_zone2: int
    after_check1: int
    after_check2: int
    after_check3: int
    after_check4: int
    after_check5: int
    final: int


class PipelineResponse(BaseModel):
    user: str
    role: str
    entry_point: str
    pipeline_timing: PipelineTimingResponse
    funnel: PipelineFunnelResponse
    candidate_set: list[CandidateNodeResponse]
