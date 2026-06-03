import type { PipelineResult } from "@/lib/types";

interface Props {
  results: PipelineResult[];
  loading: boolean;
}

export function ComparisonView({ results, loading }: Props) {
  return (
    <div className="rounded-xl border border-slate-200 bg-white p-4 shadow-sm">
      <h2 className="text-sm font-semibold uppercase tracking-wide text-slate-500 mb-3">
        Same graph, different users
      </h2>
      {loading && (
        <p className="text-sm text-slate-500">Running comparison pipelines…</p>
      )}
      <div className="grid gap-3 sm:grid-cols-3">
        {results.map((result) => (
          <div
            key={result.user}
            className="rounded-lg border border-slate-100 bg-slate-50 p-3 text-sm"
          >
            <div className="font-semibold text-slate-900">{result.user_name}</div>
            <div className="text-xs text-slate-500 mt-0.5">
              {result.role} · L{result.ceiling_level} · {result.department}
            </div>
            <dl className="mt-2 space-y-1 font-mono text-xs">
              <div className="flex justify-between">
                <dt>BFS</dt>
                <dd>{result.funnel.after_bfs}</dd>
              </div>
              <div className="flex justify-between">
                <dt>+ Zone 2</dt>
                <dd>{result.funnel.after_zone2}</dd>
              </div>
              <div className="flex justify-between font-semibold text-violet-700">
                <dt>Final</dt>
                <dd>{result.funnel.final}</dd>
              </div>
              <div className="flex justify-between text-slate-500">
                <dt>Time</dt>
                <dd>{result.pipeline_timing.total_ms.toFixed(0)} ms</dd>
              </div>
            </dl>
          </div>
        ))}
      </div>
    </div>
  );
}
