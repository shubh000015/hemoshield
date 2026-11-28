const ZONES = ["FH ↔ L malar", "FH ↔ R malar", "L ↔ R malar"];

export default function CoherenceMeter({ coherence = 0, pairs = [0, 0, 0] }) {
  const gated = coherence > 0.6;
  return (
    <div className="panel p-4">
      <div className="mb-2 flex items-center justify-between">
        <div className="text-[10px] text-zinc-500">
          3-zone capillary coherence <span className="text-zinc-600">· gate 0.60</span>
        </div>
        <div className={`font-mono text-sm tabular-nums ${gated ? "text-verified" : "text-caution"}`}>{coherence.toFixed(3)}</div>
      </div>
      <div className="relative mb-3 h-2 bg-white/10">
        <div className={`h-full ${gated ? "bg-verified" : "bg-white/60"}`} style={{ width: `${Math.max(0, Math.min(1, coherence)) * 100}%` }} />
        <div className="absolute top-0 h-2 w-px bg-white/70" style={{ left: "60%" }} />
      </div>
      <div className="space-y-1.5">
        {ZONES.map((label, i) => {
          const v = pairs[i] ?? 0;
          return (
            <div key={label} className="flex items-center gap-2 font-mono text-[10px]">
              <span className="w-[108px] text-zinc-500">{label}</span>
              <div className="h-1.5 flex-1 bg-white/10">
                <div className="h-full bg-white/50" style={{ width: `${Math.max(0, Math.min(1, v)) * 100}%` }} />
              </div>
              <span className="w-10 text-right tabular-nums text-zinc-300">{v.toFixed(2)}</span>
            </div>
          );
        })}
      </div>
    </div>
  );
}