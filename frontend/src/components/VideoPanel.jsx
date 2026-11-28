import { useRef } from "react";
import { Camera, Pause, Play, Upload, Zap } from "lucide-react";
import StatusBadge from "./StatusBadge.jsx";
import RoiFrequencyCards from "./RoiFrequencyCards.jsx";
import ForensicLog from "./ForensicLog.jsx";

export default function VideoPanel({
  data,
  connected,
  mode,
  fileName,
  onLive,
  onUpload,
  onFlash,
  timeline,
  onClearLog,
}) {
  const inputRef = useRef(null);
  const frame = data.frame ? `data:image/jpeg;base64,${data.frame}` : null;
  const q = data.quality || {};
  const tracker = data.tracker === "landmarker" ? "468 pts locked" : "Haar fallback";
  const stability = q.motion != null ? `${Math.max(0, 100 - q.motion * 200).toFixed(1)}%` : "—";
  const lux = q.luma != null ? `${Math.round(q.luma)} lm` : "—";
  const orient =
    data.pose?.passed || data.verdict?.pose_ok
      ? "Pose verified"
      : data.reason === "HOLD_STILL"
        ? "Hold still"
        : data.face_detected
          ? "Optimal"
          : "No face";

  return (
    <section className="flex flex-col gap-4">
      <div className="panel flex flex-col overflow-hidden">
        <div className="flex items-center justify-between border-b border-white/10 bg-surface-raised px-4 py-2 text-xs">
          <div className="flex items-center gap-2 text-zinc-400">
            <span className="text-zinc-200">Biometric stream</span>
            <span className="font-mono text-[10px]">{mode === "live" ? "LIVE" : "FILE"}</span>
          </div>
          <span className="font-mono text-zinc-400">
            FPS <span className="ml-1 font-medium text-zinc-200">{(q.fps ?? 0).toFixed(1)}</span>
          </span>
        </div>

        <div className="hud-corners relative aspect-[16/11] w-full bg-black">
          <span className="hud-bl" />
          <span className="hud-br" />
          {frame ? (
            <img src={frame} alt="Biometric stream" className="h-full w-full object-contain" />
          ) : (
            <div className="flex h-full flex-col items-center justify-center gap-2 px-6 text-center">
              <p className="text-sm font-medium text-white">Camera access required</p>
              <p className="max-w-sm text-xs leading-relaxed text-zinc-400">
                Optical frames are evaluated for subcutaneous hemodynamics; use live webcam or upload a test clip.
              </p>
            </div>
          )}
          <div className="scanlines absolute inset-0" />
          <div className="scan-beam pointer-events-none absolute left-0 right-0 h-px bg-gradient-to-r from-transparent via-white/50 to-transparent" />
          <div className="absolute bottom-3 left-3 right-3">
            <StatusBadge verdict={data.verdict} face={data.face_detected} />
          </div>
        </div>

        <div className="grid grid-cols-2 gap-2 border-t border-white/10 bg-[#0f0f12] p-2.5 text-xs sm:grid-cols-4">
          <Telemetry label="Face mesh" value={tracker} />
          <Telemetry label="Tracking stability" value={stability} />
          <Telemetry label="Skin luma" value={lux} />
          <Telemetry label="Orientation" value={orient} />
        </div>

        <div className="flex flex-wrap items-center justify-between gap-2 border-t border-white/10 bg-surface-bar p-2.5">
          <div className="flex flex-wrap gap-2">
            <button type="button" onClick={onLive} className="btn-ghost flex items-center gap-1.5">
              <Camera size={14} /> Live webcam
            </button>
            <button type="button" onClick={() => inputRef.current?.click()} className="btn-ghost flex items-center gap-1.5">
              <Upload size={14} /> Upload test video
            </button>
            <input
              ref={inputRef}
              type="file"
              accept="video/*"
              className="hidden"
              onChange={(e) => {
                const file = e.target.files?.[0];
                if (file) onUpload(file);
                e.target.value = "";
              }}
            />
            <span className={`btn-ghost flex items-center gap-1 ${connected ? "text-verified" : "text-alert"}`}>
              {connected ? <Play size={14} /> : <Pause size={14} />}
              {connected ? "Scan active" : "Paused"}
            </span>
          </div>
          <button type="button" onClick={onFlash} className="btn-ghost flex items-center gap-1.5">
            <Zap size={14} /> Trigger luma probe
          </button>
        </div>
        {mode === "file" && fileName ? (
          <div className="border-t border-white/10 px-3 py-1.5 font-mono text-[10px] text-zinc-500">Source: {fileName}</div>
        ) : null}
      </div>

      <RoiFrequencyCards bpm={data.bpm} pairs={data.pairs} />
      <ForensicLog timeline={timeline} onClear={onClearLog} />
    </section>
  );
}

function Telemetry({ label, value }) {
  return (
    <div className="panel-inset flex flex-col p-2">
      <span className="text-[11px] text-zinc-400">{label}</span>
      <span className="mt-0.5 font-mono text-xs text-zinc-200">{value}</span>
    </div>
  );
}