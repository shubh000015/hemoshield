import { Play } from "lucide-react";

const FALLBACK = [
  { id: "live", title: "Real face — webcam", mode: "live", policy: "demo" },
  { id: "phone", title: "Phone replay attack", mode: "live", policy: "kyc" },
  { id: "upload_fake", title: "Upload fake clip", mode: "file", policy: "upload" },
];

export default function DemoPanel({ scenarios, onScenario, onExport, sessionId }) {
  const list = scenarios?.length ? scenarios : FALLBACK;
  return (
    <div className="panel p-4">
      <div className="mb-2 flex items-center justify-between text-[10px] text-zinc-500">
        <span className="font-medium text-zinc-300">Demo scenarios</span>
        {sessionId ? <span className="font-mono text-verified">Session {sessionId.slice(0, 8)}</span> : null}
      </div>
      <div className="grid grid-cols-2 gap-1.5">
        {list.map((s) => (
          <button
            key={s.id}
            type="button"
            onClick={() => onScenario(s)}
            className="flex items-center gap-1.5 rounded border border-white/10 px-2 py-2 text-left font-mono text-[10px] text-zinc-300 hover:border-caution/40 hover:text-caution"
          >
            <Play size={11} />
            {s.title}
          </button>
        ))}
      </div>
      <button type="button" onClick={onExport} className="btn-ghost mt-2 w-full py-2 tracking-wide">
        Export forensic report (JSON)
      </button>
    </div>
  );
}