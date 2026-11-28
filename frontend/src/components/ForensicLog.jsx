export default function ForensicLog({ timeline, onClear }) {
  const lines = timeline?.length ? timeline : [{ kind: "info", reason: "Awaiting stream…" }];
  return (
    <div className="panel flex flex-col gap-2 p-3.5">
      <div className="flex items-center justify-between border-b border-white/10 pb-2">
        <span className="text-xs font-medium text-zinc-200">Forensic telemetry stream</span>
        <button type="button" onClick={() => onClear?.()} className="rounded px-2 py-0.5 text-[11px] text-zinc-400 hover:bg-white/5 hover:text-white">
          Clear
        </button>
      </div>
      <div className="panel-inset flex max-h-28 flex-col gap-1 overflow-y-auto p-2.5 font-mono text-[11px] text-zinc-400">
        {lines
          .slice()
          .reverse()
          .map((e, i) => (
            <div key={i} className="flex gap-1.5 leading-tight">
              <span className="text-zinc-500">[{typeof e.t === "number" ? e.t.toFixed(1) : "—"}s]</span>
              <span className="text-zinc-500">[{e.kind?.toUpperCase() || "LOG"}]</span>
              <span>
                {e.status || ""} {e.reason || e.kind || ""}
              </span>
            </div>
          ))}
      </div>
    </div>
  );
}