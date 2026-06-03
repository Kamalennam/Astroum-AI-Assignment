export interface UserProfile {
  id: string;
  org_id: string;
  name: string;
  role: string;
  department: string;
  ceiling_level: number;
  write_ceiling: number | null;
  compliance_clearance: string[];
  status: string;
}

export interface HierarchyLevel {
  id: string;
  org_id: string;
  level_number: number;
  level_name: string;
  department: string | null;
  parent_ids: string[];
  zone: number;
}

export interface PipelineTiming {
  cache_load_ms?: number;
  permission_compile_ms: number;
  bfs_ms: number;
  zone2_inject_ms: number;
  check1_ms: number;
  check2_ms: number;
  check3_ms: number;
  check4_ms: number;
  check5_ms: number;
  total_ms: number;
}

export interface PipelineFunnel {
  total_nodes: number;
  after_bfs: number;
  after_zone2: number;
  after_check1: number;
  after_check2: number;
  after_check3: number;
  after_check4: number;
  after_check5: number;
  final: number;
}

export interface CandidateNode {
  id: string;
  title: string;
  content: string;
  importance: number;
  zone: number;
  type: string;
  status: string;
  hierarchy_level_id: string | null;
  hierarchy_level: number | null;
  distance_from_entry: number | null;
  compression_hint: string;
  compliance_tags: string[];
  derivability_score: number;
  immutable: boolean;
  edges: { edge_type: string; peer_id: string; direction: string }[];
}

export interface PipelineResult {
  user: string;
  user_name: string;
  role: string;
  department: string;
  ceiling_level: number;
  entry_point: string;
  include_zone2: boolean;
  reachable_hierarchy_ids: string[];
  pipeline_timing: PipelineTiming;
  funnel: PipelineFunnel;
  candidate_set: CandidateNode[];
}
