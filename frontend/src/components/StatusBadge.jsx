const COPY = {
  AUTHENTIC: {
    label: "Verified biological human",
    wrap: "border-verified/40 bg-black/55",
    text: "text-verified",
    bar: "bg-verified",
  },
  DEEPFAKE: {
    label: "Synthetic / deepfake detected",
    wrap: "border-alert/40 bg-black/55",
    text: "text-alert",
    bar: "bg-alert",
  },
  ANALYZING: {
    label: "Acquisition in progress",
    wrap: "border-white/20 bg-black/55",
    text: "text-zinc-200",
    bar: "bg-white",
  },
  NO_FACE: {
    label: "No subject in frame",
    wrap: "border-white/10 bg-black/55",
    text: "text-zinc-400",
    bar: "bg-zinc-500",
  },
};

const REASONS = {
  SCANNING: "Scanning skin texture and capillary signal",
  LIVE_TEXTURE: "Genuine skin texture · pulse building",
  LIVE_TEXTURE_PULSE: "Texture + vascular pulse agreement",
  SPOOF_TEXTURE: "Screen / print / mask artefacts",
  AMBIGUOUS_TEXTURE: "Texture inconclusive — square to camera",
  PULSE_LOCK: "Locking pulse across forehead and malar zones",
  NO_PULSE: "No coherent vascular pulse in file upload",
  PULSE_COHERENT: "Coherent pulse across ROI matrix",
  NO_FACE: "Bring face into biometric viewport",
  FLASH_REQUIRED: "Complete screen-flash probe (KYC)",
  POSE_REQUIRED: "Complete head-turn challenge",
  FROZEN_REPLAY: "Frozen or looped video detected",
  IDENTITY_DRIFT: "Face does not match enrollment",
  SYNTHETIC_FACE: "Synthetic face signature on crop",
};

export default function StatusBadge({ verdict, face }) {
  const status = verdict?.status || "ANALYZING";
  const cfg = COPY[status] || COPY.ANALYZING;
  const conf = verdict?.confidence || 0;
  return (
    <div className={`rounded-lg border px-3 py-2 backdrop-blur-md ${cfg.wrap}`}>
      <div className="flex items-center justify-between gap-3">
        <div className="min-w-0">
          <div className="font-mono text-[9px] uppercase tracking-[0.2em] text-zinc-400">Forensic classification</div>
          <div className={`text-sm font-medium tracking-tight ${cfg.text}`}>{cfg.label}</div>
          <div className="truncate font-mono text-[10px] text-zinc-500">{REASONS[verdict?.reason] || verdict?.reason}</div>
        </div>
        <div className="shrink-0 text-right font-mono text-[10px] text-zinc-400">
          <div className={face ? "text-verified" : "text-alert"}>{face ? "FACE LOCK" : "NO FACE"}</div>
          <div className={`text-base tabular-nums ${cfg.text}`}>{conf ? `${Math.round(conf * 100)}%` : "—"}</div>
        </div>
      </div>
      <div className="mt-2 h-[2px] overflow-hidden bg-white/10">
        <div className={`h-full ${cfg.bar}`} style={{ width: `${conf * 100}%` }} />
      </div>
    </div>
  );
}