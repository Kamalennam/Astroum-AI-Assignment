"use client";

import { useCallback, useEffect, useState } from "react";
import { AddUserForm } from "@/components/AddUserForm";
import { CandidateTable } from "@/components/CandidateTable";
import { ComparisonView } from "@/components/ComparisonView";
import { DAGViewer } from "@/components/DAGViewer";
import { FilterFunnel } from "@/components/FilterFunnel";
import { getHierarchy, healthCheck, listUsers, runPipeline } from "@/lib/api";
import type { HierarchyLevel, PipelineResult, UserProfile } from "@/lib/types";

/** Pick up to 3 users with distinct roles for comparison (all from database). */
function pickCompareUsers(users: UserProfile[]): UserProfile[] {
  const picked: UserProfile[] = [];
  const seenRoles = new Set<string>();
  for (const user of users) {
    if (seenRoles.has(user.role)) continue;
    seenRoles.add(user.role);
    picked.push(user);
    if (picked.length >= 3) break;
  }
  if (picked.length < 3) {
    for (const user of users) {
      if (!picked.find((p) => p.id === user.id)) {
        picked.push(user);
        if (picked.length >= 3) break;
      }
    }
  }
  return picked;
}

export default function Home() {
  const [users, setUsers] = useState<UserProfile[]>([]);
  const [hierarchy, setHierarchy] = useState<HierarchyLevel[]>([]);
  const [selectedUserId, setSelectedUserId] = useState("");
  const [includeZone2, setIncludeZone2] = useState(true);
  const [result, setResult] = useState<PipelineResult | null>(null);
  const [compareResults, setCompareResults] = useState<PipelineResult[]>([]);
  const [dataSource, setDataSource] = useState<string>("");
  const [loading, setLoading] = useState(false);
  const [compareLoading, setCompareLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const selectedUser = users.find((u) => u.id === selectedUserId);
  const orgId = selectedUser?.org_id ?? users[0]?.org_id ?? "";

  const loadHierarchy = useCallback(async (oid: string) => {
    if (!oid) return;
    const levels = await getHierarchy(oid);
    setHierarchy(levels);
  }, []);

  const refreshUsers = useCallback(async (oid?: string) => {
    const userList = await listUsers(oid);
    setUsers(userList);
    if (userList.length && !userList.some((u) => u.id === selectedUserId)) {
      setSelectedUserId(userList[0].id);
    }
    return userList;
  }, [selectedUserId]);

  useEffect(() => {
    async function init() {
      try {
        const health = await healthCheck();
        setDataSource(health.data_source);
        if (health.status === "degraded" && health.hint) {
          setError(health.hint);
        }
        const userList = await listUsers();
        setUsers(userList);
        if (userList.length) {
          setSelectedUserId((current) =>
            current && userList.some((u) => u.id === current)
              ? current
              : userList[0].id,
          );
        }
      } catch (err) {
        setError(
          err instanceof Error
            ? err.message
            : "Failed to connect to API. Start backend: uvicorn backend.main:app --reload",
        );
      }
    }
    init();
  }, []);

  useEffect(() => {
    if (orgId) {
      loadHierarchy(orgId).catch((err) => {
        setError(err instanceof Error ? err.message : "Failed to load hierarchy");
      });
    }
  }, [orgId, loadHierarchy]);

  const handleRun = useCallback(async () => {
    if (!selectedUserId) return;
    setLoading(true);
    setError(null);
    try {
      const pipelineResult = await runPipeline(selectedUserId, includeZone2);
      setResult(pipelineResult);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Pipeline failed");
      setResult(null);
    } finally {
      setLoading(false);
    }
  }, [selectedUserId, includeZone2]);

  const handleCompare = useCallback(async () => {
    const toCompare = pickCompareUsers(users);
    if (toCompare.length < 2) {
      setError("Add at least 2 users in Supabase to run comparison.");
      return;
    }
    setCompareLoading(true);
    setError(null);
    try {
      const results = await Promise.all(
        toCompare.map((u) => runPipeline(u.id, true)),
      );
      setCompareResults(results);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Comparison failed");
    } finally {
      setCompareLoading(false);
    }
  }, [users]);

  const compareLabel =
    users.length >= 2
      ? `Compare ${pickCompareUsers(users).map((u) => u.name.split(" ")[0]).join(" / ")}`
      : "Compare users";

  return (
    <div className="min-h-full bg-slate-100 text-slate-900">
      <header className="border-b border-slate-200 bg-white">
        <div className="mx-auto max-w-7xl px-4 py-5 sm:px-6">
          <h1 className="text-2xl font-bold tracking-tight">
            Astroum — BRAHMO Rules Engine
          </h1>
          <p className="mt-1 text-sm text-slate-600">
            BFS + 5-check filter · Zero LLM · All users and graph data from Supabase
          </p>
          {dataSource && (
            <p className="mt-1 text-xs font-mono text-slate-400">
              Data source: {dataSource} · {users.length} users loaded from database
            </p>
          )}
        </div>
      </header>

      <main className="mx-auto max-w-7xl px-4 py-6 sm:px-6 space-y-6">
        {orgId && (
          <AddUserForm
            defaultOrgId={orgId}
            onCreated={async () => {
              await refreshUsers(orgId);
            }}
          />
        )}

        <section className="rounded-xl border border-slate-200 bg-white p-4 shadow-sm flex flex-wrap gap-4 items-end">
          <label className="flex flex-col gap-1 text-sm min-w-[240px]">
            <span className="font-medium text-slate-700">User</span>
            <select
              className="rounded-lg border border-slate-300 px-3 py-2 bg-white"
              value={selectedUserId}
              onChange={(e) => setSelectedUserId(e.target.value)}
              disabled={!users.length}
            >
              {users.length === 0 && <option value="">No users in database</option>}
              {users.map((user) => (
                <option key={user.id} value={user.id}>
                  {user.name} — {user.role}, L{user.ceiling_level}, {user.department}
                </option>
              ))}
            </select>
          </label>

          <label className="flex items-center gap-2 text-sm pb-2 cursor-pointer">
            <input
              type="checkbox"
              checked={includeZone2}
              onChange={(e) => setIncludeZone2(e.target.checked)}
              className="rounded"
            />
            <span>Zone 2 global injection</span>
          </label>

          <button
            type="button"
            onClick={handleRun}
            disabled={loading || !selectedUserId}
            className="rounded-lg bg-violet-600 px-5 py-2 text-sm font-semibold text-white hover:bg-violet-700 disabled:opacity-50"
          >
            {loading ? "Running…" : "Run pipeline"}
          </button>

          <button
            type="button"
            onClick={handleCompare}
            disabled={compareLoading || users.length < 2}
            className="rounded-lg border border-violet-300 px-5 py-2 text-sm font-semibold text-violet-700 hover:bg-violet-50 disabled:opacity-50"
          >
            {compareLoading ? "Comparing…" : compareLabel}
          </button>
        </section>

        {selectedUser && (
          <p className="text-sm text-slate-600">
            Org <strong>{selectedUser.org_id}</strong> · department{" "}
            <strong>{selectedUser.department}</strong> · ceiling{" "}
            <strong>L{selectedUser.ceiling_level}</strong>
            {selectedUser.compliance_clearance.length > 0 && (
              <> · clearance: {selectedUser.compliance_clearance.join(", ")}</>
            )}
          </p>
        )}

        {error && (
          <div className="rounded-lg bg-red-50 border border-red-200 text-red-800 text-sm p-3">
            {error}
          </div>
        )}

        {result && (
          <>
            <div className="grid gap-2 sm:grid-cols-2 lg:grid-cols-4 text-sm">
              <div className="rounded-lg bg-white border p-3">
                <div className="text-slate-500 text-xs">Entry point</div>
                <div className="font-mono font-medium">{result.entry_point}</div>
              </div>
              <div className="rounded-lg bg-white border p-3">
                <div className="text-slate-500 text-xs">Pipeline time</div>
                <div className="font-mono font-medium">
                  {result.pipeline_timing.total_ms.toFixed(1)} ms · Zero LLM
                </div>
              </div>
              <div className="rounded-lg bg-white border p-3">
                <div className="text-slate-500 text-xs">Funnel</div>
                <div className="font-mono font-medium">
                  {result.funnel.total_nodes} → {result.funnel.final}
                </div>
              </div>
              <div className="rounded-lg bg-white border p-3 sm:col-span-2">
                <div className="text-slate-500 text-xs">Timing breakdown (ms)</div>
                <div className="font-mono text-[10px]">
                  cache {result.pipeline_timing.cache_load_ms ?? 0} · bfs{" "}
                  {result.pipeline_timing.bfs_ms} · checks C1–C5{" "}
                  {(
                    result.pipeline_timing.check1_ms +
                    result.pipeline_timing.check2_ms +
                    result.pipeline_timing.check3_ms +
                    result.pipeline_timing.check4_ms +
                    result.pipeline_timing.check5_ms
                  ).toFixed(2)}
                </div>
              </div>
            </div>

            <div className="grid gap-6 lg:grid-cols-2">
              <FilterFunnel funnel={result.funnel} includeZone2={result.include_zone2} />
              <DAGViewer
                levels={hierarchy}
                entryPoint={result.entry_point}
                reachableIds={result.reachable_hierarchy_ids}
              />
            </div>

            <CandidateTable nodes={result.candidate_set} />
          </>
        )}

        {(compareResults.length > 0 || compareLoading) && (
          <ComparisonView results={compareResults} loading={compareLoading} />
        )}
      </main>
    </div>
  );
}
