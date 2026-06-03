import type { PipelineFunnel } from "@/lib/types";

const STAGES: { key: keyof PipelineFunnel; label: string; color: string }[] = [
  { key: "total_nodes", label: "Total graph", color: "bg-slate-400" },
  { key: "after_bfs", label: "After BFS", color: "bg-sky-500" },
  { key: "after_zone2", label: "+ Zone 2", color: "bg-cyan-500" },
  { key: "after_check1", label: "Isolation", color: "bg-emerald-500" },
  { key: "after_check2", label: "Compliance", color: "bg-lime-500" },
  { key: "after_check3", label: "Permission", color: "bg-amber-500" },
  { key: "after_check4", label: "Temporal", color: "bg-orange-500" },
  { key: "after_check5", label: "Derivability", color: "bg-rose-500" },
  { key: "final", label: "Final set", color: "bg-violet-600" },
];

interface Props {
  funnel: PipelineFunnel;
  includeZone2: boolean;
}

export function FilterFunnel({ funnel, includeZone2 }: Props) {
  const max = funnel.total_nodes || 1;

  return (
    <div className="space-y-3 rounded-xl border border-slate-200 bg-white p-4 shadow-sm">
      <h2 className="text-sm font-semibold uppercase tracking-wide text-slate-500">
        Filter funnel
      </h2>
      {!includeZone2 && (
        <p className="text-xs text-amber-700 bg-amber-50 rounded px-2 py-1">
          Zone 2 injection disabled — global safety nodes may be missing.
        </p>
      )}
      <div className="space-y-2">
        {STAGES.map(({ key, label, color }) => {
          const value = funnel[key];
          const width = Math.max(4, Math.round((value / max) * 100));
          return (
            <div key={key} className="grid grid-cols-[120px_1fr_48px] items-center gap-2 text-sm">
              <span className="text-slate-600 truncate">{label}</span>
              <div className="h-3 rounded-full bg-slate-100 overflow-hidden">
                <div
                  className={`h-full rounded-full ${color} transition-all duration-500`}
                  style={{ width: `${width}%` }}
                />
              </div>
              <span className="font-mono text-right text-slate-800">{value}</span>
            </div>
          );
        })}
      </div>
    </div>
  );
}
