function Card({ title, hz, pair, ok }) {
  const pct = Math.min(100, Math.max(8, Math.abs(pair) * 100));
  return (
    <div className="panel flex flex-col gap-2 p-3">
      <span className="text-xs font-medium text-zinc-400">{title}</span>
      <div className="flex items-baseline justify-between text-xs">
        <span className="text-zinc-500">Peak frequency</span>
        <span className="font-mono text-zinc-200">{hz > 0 ? `${(hz / 60).toFixed(2)} Hz` : "— Hz"}</span>
      </div>
      <div className="h-1 w-full overflow-hidden rounded-full border border-white/5 bg-black/40">
        <div className={`h-full rounded-full transition-all ${ok ? "bg-verified" : "bg-zinc-400"}`} style={{ width: `${pct}%` }} />
      </div>
      <span className="font-mono text-[10px] text-zinc-500">r = {pair?.toFixed(2) ?? "0.00"}</span>
    </div>
  );
}

export default function RoiFrequencyCards({ bpm, pairs }) {
  const [fh, lc, rc] = pairs || [0, 0, 0];
  return (
    <div className="grid grid-cols-1 gap-3 sm:grid-cols-3">
      <Card title="Forehead (F-ROI)" hz={bpm} pair={fh} ok={fh > 0.3} />
      <Card title="Left malar (LC-ROI)" hz={bpm} pair={lc} ok={lc > 0.3} />
      <Card title="Right malar (RC-ROI)" hz={bpm} pair={rc} ok={rc > 0.3} />
    </div>
  );
}