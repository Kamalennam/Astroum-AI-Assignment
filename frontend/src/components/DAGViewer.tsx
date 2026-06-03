import type { HierarchyLevel } from "@/lib/types";

interface Props {
  levels: HierarchyLevel[];
  entryPoint: string | null;
  reachableIds: string[];
}

export function DAGViewer({ levels, entryPoint, reachableIds }: Props) {
  const reachable = new Set(reachableIds);
  const byLevel = [...levels].sort(
    (a, b) => a.level_number - b.level_number || a.id.localeCompare(b.id),
  );

  return (
    <div className="rounded-xl border border-slate-200 bg-white p-4 shadow-sm h-full overflow-auto max-h-[520px]">
      <h2 className="text-sm font-semibold uppercase tracking-wide text-slate-500 mb-3">
        Hierarchy DAG
      </h2>
      <ul className="space-y-1 font-mono text-xs">
        {byLevel.map((level) => {
          const isEntry = level.id === entryPoint;
          const isReachable = reachable.has(level.id);
          const isGlobal = level.zone === 2;
          return (
            <li
              key={level.id}
              className={`rounded px-2 py-1 border ${
                isEntry
                  ? "border-violet-400 bg-violet-50 text-violet-900"
                  : isReachable
                    ? "border-emerald-200 bg-emerald-50 text-emerald-900"
                    : "border-slate-100 bg-slate-50 text-slate-400"
              }`}
            >
              <span className="font-semibold">L{level.level_number}</span>{" "}
              {level.level_name}
              {level.department ? ` · ${level.department}` : ""}
              {isEntry && " ← entry"}
              {isGlobal && " ◆ Zone 2"}
              {!isReachable && !isGlobal && " ○"}
            </li>
          );
        })}
      </ul>
      <p className="mt-3 text-[10px] text-slate-500">
        ● Reachable via upward BFS · ○ Not on path · ◆ Global hierarchy (Zone 2 nodes
        injected separately)
      </p>
    </div>
  );
}
