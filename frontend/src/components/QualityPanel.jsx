import { Aperture, Move, Sun, Gauge } from "lucide-react";

function Meter({ icon: Icon, label, value, ratio, ok }) {
  return (
    <div className="flex items-center gap-2 font-mono text-[10px]">
      <Icon size={12} className={ok ? "text-verified" : "text-caution"} />
      <span className="w-20 text-zinc-500">{label}</span>
      <div className="h-1.5 flex-1 bg-white/10">
        <div className={`h-full ${ok ? "bg-verified" : "bg-caution"}`} style={{ width: `${Math.max(2, Math.min(1, ratio) * 100)}%` }} />
      </div>
      <span className="w-16 text-right tabular-nums text-zinc-300">{value}</span>
    </div>
  );
}

export default function QualityPanel({ quality, tracker }) {
  if (!quality) return null;
  const { motion = 0, motion_gate = 0.35, saturation = 0, luma = 0, exposure, gain, locked, fps = 0 } = quality;
  return (
    <div className="panel p-4">
      <div className="mb-2 flex items-center justify-between text-[10px] text-zinc-500">
        <span className="font-medium text-zinc-300">Signal integrity</span>
        <span className="font-mono">
          {tracker === "landmarker" ? "MediaPipe" : "Haar"} · {fps.toFixed(0)} FPS
        </span>
      </div>
      <div className="space-y-1.5">
        <Meter icon={Move} label="Motion" value={`${motion.toFixed(2)}/s`} ratio={motion / motion_gate} ok={motion <= motion_gate} />
        <Meter icon={Sun} label="Skin luma" value={luma.toFixed(0)} ratio={luma / 200} ok={luma >= 40} />
        <Meter icon={Aperture} label="Clipping" value={`${(saturation * 100).toFixed(1)}%`} ratio={saturation / 0.15} ok={saturation < 0.15} />
        <div className="flex items-center gap-2 font-mono text-[10px]">
          <Gauge size={12} className={locked ? "text-verified" : "text-caution"} />
          <span className="w-20 text-zinc-500">Exposure</span>
          <span className="text-zinc-300">{exposure == null ? "File source" : `2^${exposure}s · gain ${gain}`}</span>
          <span className={`ml-auto ${locked ? "text-verified" : "text-caution"}`}>{locked ? "Locked" : "Tuning"}</span>
        </div>
      </div>
    </div>
  );
}