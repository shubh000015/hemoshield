import { ScanFace, HeartPulse, Eye, Zap, RotateCcw } from "lucide-react";

function Row({ icon: Icon, label, value, ratio, tone, note }) {
  const color = { ok: "text-verified", bad: "text-alert", wait: "text-caution" }[tone];
  const bar = { ok: "bg-verified", bad: "bg-alert", wait: "bg-caution" }[tone];
  return (
    <div className="space-y-1">
      <div className="flex items-center gap-2 font-mono text-[10px]">
        <Icon size={13} className={color} />
        <span className="flex-1 tracking-wide text-zinc-500">{label}</span>
        <span className={`tabular-nums ${color}`}>{value}</span>
      </div>
      <div className="h-1.5 bg-white/10">
        <div className={`h-full ${bar} transition-[width] duration-300`} style={{ width: `${Math.max(2, Math.min(1, ratio) * 100)}%` }} />
      </div>
      <div className="font-mono text-[9px] text-zinc-500">{note}</div>
    </div>
  );
}

export default function EvidencePanel({ verdict, antispoof, status, deepfake, challenge }) {
  const live = verdict?.liveness;
  const pulse = verdict?.pulse || 0;
  const blinks = verdict?.blinks || 0;
  const camera = verdict?.live_source !== false;
  const pol = verdict?.policy?.label || "—";
  const texTone = live == null ? "wait" : live >= 0.75 ? "ok" : live < 0.4 ? "bad" : "wait";
  const pulseTone = status === "CALIBRATING" ? "wait" : pulse > 0.3 ? "ok" : camera ? "wait" : "bad";
  const flashOk = verdict?.flash_ok || challenge?.result?.passed;
  const poseOk = verdict?.pose_ok;
  const df = deepfake?.real;
  return (
    <div className="panel p-4">
      <div className="mb-2.5 flex items-center justify-between text-[10px] text-zinc-500">
        <span className="font-medium tracking-wide text-zinc-300">Evidence fusion</span>
        <span className="max-w-[55%] truncate font-mono text-caution">{pol}</span>
      </div>
      <div className="space-y-2.5">
        <Row
          icon={ScanFace}
          label="Skin texture (MiniFASNet ×3)"
          value={live == null ? (antispoof?.available === false ? "Offline" : "—") : `${Math.round(live * 100)}% real`}
          ratio={live ?? 0}
          tone={texTone}
          note={`PAD ensemble · screen, print, mask${antispoof?.latency_ms ? ` · ${antispoof.latency_ms} ms` : ""}`}
        />
        <Row
          icon={HeartPulse}
          label="Vascular pulse (POS rPPG)"
          value={status === "CALIBRATING" ? "Locking" : `${Math.round(pulse * 100)}% of window`}
          ratio={pulse}
          tone={pulseTone}
          note={camera ? "Confidence booster on webcam" : "Required on upload policy"}
        />
        <Row
          icon={Eye}
          label="Spontaneous blinks"
          value={`${blinks} / min`}
          ratio={blinks / 12}
          tone={blinks > 0 ? "ok" : "wait"}
          note="MediaPipe blendshapes"
        />
        <Row
          icon={Zap}
          label="Luma probe"
          value={flashOk ? "Pass" : challenge?.active ? "Running" : "Pending"}
          ratio={flashOk ? 1 : 0.2}
          tone={flashOk ? "ok" : "wait"}
          note="Cyan/amber cheek chrominance (KYC gate)"
        />
        <Row
          icon={RotateCcw}
          label="Pose liveness"
          value={poseOk ? "Pass" : "Pending"}
          ratio={poseOk ? 1 : 0.15}
          tone={poseOk ? "ok" : "wait"}
          note="Head yaw challenge"
        />
        {df != null ? (
          <Row
            icon={ScanFace}
            label="Synthetic face score"
            value={`${Math.round(df * 100)}% real`}
            ratio={df}
            tone={df < 0.35 ? "bad" : "ok"}
            note="ONNX face-crop veto"
          />
        ) : null}
      </div>
    </div>
  );
}