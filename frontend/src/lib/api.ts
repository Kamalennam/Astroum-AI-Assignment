import type { HierarchyLevel, PipelineResult, UserProfile } from "./types";

const API_BASE =
  process.env.NEXT_PUBLIC_API_URL?.replace(/\/$/, "") || "http://localhost:8000";

async function fetchJson<T>(path: string, init?: RequestInit): Promise<T> {
  const response = await fetch(`${API_BASE}${path}`, {
    ...init,
    headers: {
      "Content-Type": "application/json",
      ...(init?.headers || {}),
    },
  });
  if (!response.ok) {
    const detail = await response.text();
    throw new Error(detail || `Request failed: ${response.status}`);
  }
  return response.json() as Promise<T>;
}

export function listUsers(orgId?: string): Promise<UserProfile[]> {
  const query = orgId ? `?org_id=${encodeURIComponent(orgId)}` : "";
  return fetchJson<UserProfile[]>(`/users${query}`);
}

export function createUser(user: UserProfile): Promise<UserProfile> {
  return fetchJson<UserProfile>("/users", {
    method: "POST",
    body: JSON.stringify(user),
  });
}

export function getHierarchy(orgId = "supra"): Promise<HierarchyLevel[]> {
  return fetchJson<HierarchyLevel[]>(`/hierarchy/${orgId}`);
}

export function runPipeline(
  userId: string,
  includeZone2 = true,
): Promise<PipelineResult> {
  return fetchJson<PipelineResult>("/pipeline/run", {
    method: "POST",
    body: JSON.stringify({ user_id: userId, include_zone2: includeZone2 }),
  });
}

export function healthCheck(): Promise<{
  status: string;
  data_source: string;
  users_loaded: number;
  table_counts?: Record<string, number>;
  hint?: string | null;
}> {
  return fetchJson("/health");
}
