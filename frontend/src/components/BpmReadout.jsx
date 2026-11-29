import { BrainCircuit, Heart } from "lucide-react";

export default function BpmReadout({ bpm, snr, status, neural, embedded, compact }) {
  const period = bpm > 20 ? 60 / bpm : 1.2;
  const color =
    status === "VERIFIED_HUMAN" ? "text-verified" : status === "SYNTHETIC_NO_PULSE" ? "text-alert" : "text-caution";
  const nn = neural?.available && neural.bpm > 0 ? neural : null;
  const inner = (
    <>
      <div className="flex items-start justify-between">
        <div className="font-mono text-[10px] text-zinc-500">Cardiac rate · POS 3-zone</div>
        <Heart size={18} className={color} style={{ animation: `bpmbeat ${period}s ease-in-out infinite` }} fill="currentColor" />
      </div>
      <div className="mt-1 flex items-end gap-3">
        <div className={`font-mono text-5xl font-semibold leading-none tabular-nums ${color}`}>{bpm > 0 ? bpm.toFixed(1) : "— —"}</div>
        <div className="mb-1 font-mono text-sm text-zinc-500">BPM</div>
      </div>
      <div className="mt-3 flex items-center justify-between font-mono text-[11px]">
        <span className="text-zinc-500">Spectral SNR · gate 4.0</span>
        <span className={snr > 4 ? "text-verified" : "text-caution"}>{snr.toFixed(1)}×</span>
      </div>
      <div className="mt-1 h-[3px] bg-white/10">
        <div className={`h-full ${snr > 4 ? "bg-verified" : "bg-caution"}`} style={{ width: `${Math.min(100, (snr / 12) * 100)}%` }} />
      </div>
      {compact ? null : (
        <div className="mt-3 flex items-center justify-between border-t border-white/10 pt-2 font-mono text-[11px]">
          <span className="flex items-center gap-1.5 text-zinc-500">
            <BrainCircuit size={13} className="text-zinc-300" /> EfficientPhys (cross-check)
          </span>
          {nn ? (
            <span className={nn.agrees ? "text-verified" : "text-caution"}>
              {nn.bpm.toFixed(1)} BPM · {nn.agrees ? "Agrees" : "Diverges"}
            </span>
          ) : (
            <span className="text-zinc-500">{neural?.available === false ? "Offline" : "Warming up"}</span>
          )}
        </div>
      )}
    </>
  );
  if (embedded) return <div>{inner}</div>;
  return <div className="panel p-4">{inner}</div>;
}