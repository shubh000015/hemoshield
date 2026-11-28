function Ring({ risk }) {
  const r = 42;
  const c = 2 * Math.PI * r;
  const offset = c * (1 - Math.min(1, risk / 100));
  return (
    <div className="relative flex h-28 w-28 shrink-0 items-center justify-center">
      <svg className="-rotate-90" viewBox="0 0 100 100" width="100%" height="100%">
        <circle cx="50" cy="50" r={r} fill="none" stroke="rgba(255,255,255,0.08)" strokeWidth="6" />
        <circle
          cx="50"
          cy="50"
          r={r}
          fill="none"
          stroke={risk > 50 ? "#ef4444" : risk > 25 ? "#f59e0b" : "#ffffff"}
          strokeWidth="6"
          strokeLinecap="round"
          strokeDasharray={c}
          strokeDashoffset={offset}
          className="transition-all duration-500"
        />
      </svg>
      <div className="absolute inset-0 flex flex-col items-center justify-center">
        <span className="font-mono text-xl font-medium text-white">{risk.toFixed(1)}%</span>
        <span className="text-[10px] text-zinc-400">Risk</span>
      </div>
    </div>
  );
}

export default function SyntheticRiskCard({ verdict, antispoof, deepfake, pairs, coherence }) {
  const live = verdict?.liveness ?? antispoof?.live;
  let risk = 50;
  if (verdict?.status === "DEEPFAKE") risk = Math.max(55, (1 - (live ?? 0.2)) * 100);
  else if (verdict?.status === "AUTHENTIC") risk = live != null ? (1 - live) * 100 : 2;
  else if (live != null) risk = (1 - live) * 100;

  const label =
    verdict?.status === "DEEPFAKE"
      ? "Presentation attack or synthetic signal"
      : risk < 15
        ? "No generative artifacts above threshold"
        : "Elevated — continue acquisition";

  const hz = pairs?.length ? ((pairs[0] + pairs[1] + pairs[2]) / 3).toFixed(2) : "—";
  const tex = live != null ? `${Math.round(live * 100)}% PAD` : "—";
  const df = deepfake?.real != null ? `${Math.round(deepfake.real * 100)}%` : "—";
  const coh = coherence != null ? `${Math.round(coherence * 100)}%` : "—";

  return (
    <div className="panel flex flex-col gap-4 p-5">
      <div>
        <h3 className="text-sm font-medium tracking-normal text-white">Synthetic & Liveness Analysis Engine</h3>
        <p className="mt-0.5 text-[11px] text-zinc-500">MiniFASNet PAD + policy fusion + rPPG cross-check</p>
      </div>
      <div className="panel-inset grid grid-cols-1 items-center gap-4 p-4 sm:grid-cols-12">
        <div className="flex items-center gap-4 sm:col-span-7">
          <Ring risk={risk} />
          <div>
            <span className="text-[11px] text-zinc-400">Synthetic probability (derived)</span>
            <p className="mt-0.5 text-xs font-medium text-zinc-200">{label}</p>
            <div className="mt-2 h-1 w-36 overflow-hidden rounded-full bg-white/10">
              <div className="h-full rounded-full bg-white transition-all" style={{ width: `${Math.min(100, risk)}%` }} />
            </div>
          </div>
        </div>
        <div className="grid grid-cols-2 gap-3 border-t border-white/10 pt-3 sm:col-span-5 sm:border-l sm:border-t-0 sm:pl-4 sm:pt-0">
          <Metric label="Texture PAD" value={tex} />
          <Metric label="Zone sync" value={coh} />
          <Metric label="DF crop score" value={df} />
          <Metric label="Pair mean r" value={hz} />
        </div>
      </div>
    </div>
  );
}

function Metric({ label, value }) {
  return (
    <div className="flex flex-col">
      <span className="text-[11px] text-zinc-400">{label}</span>
      <span className="mt-0.5 font-mono text-xs text-zinc-200">{value}</span>
    </div>
  );
}