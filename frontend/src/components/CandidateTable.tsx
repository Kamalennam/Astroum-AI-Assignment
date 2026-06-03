import type { CandidateNode } from "@/lib/types";

const TYPE_COLORS: Record<string, string> = {
  CONSTRAINT: "bg-red-100 text-red-800",
  DECISION: "bg-amber-100 text-amber-800",
  ANTI_PATTERN: "bg-orange-100 text-orange-800",
  FACT: "bg-blue-100 text-blue-800",
};

interface Props {
  nodes: CandidateNode[];
}

export function CandidateTable({ nodes }: Props) {
  if (!nodes.length) {
    return (
      <p className="text-sm text-slate-500 p-4">No nodes in candidate set.</p>
    );
  }

  const grouped = nodes.reduce<Record<string, CandidateNode[]>>((acc, node) => {
    const key = node.type;
    acc[key] = acc[key] || [];
    acc[key].push(node);
    return acc;
  }, {});

  return (
    <div className="rounded-xl border border-slate-200 bg-white shadow-sm overflow-hidden max-h-[520px] overflow-y-auto">
      <div className="sticky top-0 bg-white border-b border-slate-100 px-4 py-3">
        <h2 className="text-sm font-semibold uppercase tracking-wide text-slate-500">
          Candidate set ({nodes.length})
        </h2>
      </div>
      <div className="divide-y divide-slate-100">
        {Object.entries(grouped).map(([type, items]) => (
          <section key={type} className="p-4">
            <h3
              className={`inline-block text-xs font-semibold px-2 py-0.5 rounded mb-2 ${TYPE_COLORS[type] || "bg-slate-100"}`}
            >
              {type} ({items.length})
            </h3>
            <ul className="space-y-3">
              {items.map((node) => (
                <li key={node.id} className="text-sm">
                  <div className="font-medium text-slate-900">{node.title}</div>
                  <p className="text-slate-600 line-clamp-2 mt-0.5">{node.content}</p>
                  <div className="flex flex-wrap gap-2 mt-1 text-[10px] text-slate-500 font-mono">
                    <span>imp {node.importance.toFixed(2)}</span>
                    <span>dist {node.distance_from_entry ?? "—"}</span>
                    <span>zone {node.zone}</span>
                    <span>L{node.hierarchy_level ?? "?"}</span>
                    <span>{node.compression_hint}</span>
                    {node.zone === 2 && (
                      <span className="text-cyan-700 font-semibold">GLOBAL</span>
                    )}
                    {node.immutable && (
                      <span className="text-purple-700">IMMUTABLE</span>
                    )}
                  </div>
                </li>
              ))}
            </ul>
          </section>
        ))}
      </div>
    </div>
  );
}
