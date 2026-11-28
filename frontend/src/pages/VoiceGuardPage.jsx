import { useCallback, useRef, useState } from "react";
import { Mic, Square, Upload, Volume2 } from "lucide-react";
import ModuleNav from "../components/ModuleNav.jsx";

const STATUS_COLOR = {
  AUTHENTIC: "text-verified",
  SYNTHETIC: "text-alert",
  INCONCLUSIVE: "text-caution",
};

export default function VoiceGuardPage() {
  const [report, setReport] = useState(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [recording, setRecording] = useState(false);
  const recorderRef = useRef(null);
  const chunksRef = useRef([]);
  const inputRef = useRef(null);

  const analyzeBlob = useCallback(async (blob, name) => {
    setBusy(true);
    setError("");
    setReport(null);
    try {
      const fd = new FormData();
      fd.append("file", blob, name);
      const res = await fetch("/voice/analyze", { method: "POST", body: fd });
      const body = await res.json();
      if (!res.ok) throw new Error(body.error || "analysis_failed");
      setReport(body);
    } catch (e) {
      setError(e.message || "Could not analyze audio");
    } finally {
      setBusy(false);
    }
  }, []);

  const onFile = (file) => {
    if (!file) return;
    analyzeBlob(file, file.name || "sample.webm");
  };

  const startRecord = async () => {
    setError("");
    try {
      const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
      const rec = new MediaRecorder(stream);
      chunksRef.current = [];
      rec.ondataavailable = (e) => {
        if (e.data.size) chunksRef.current.push(e.data);
      };
      rec.onstop = () => {
        stream.getTracks().forEach((t) => t.stop());
        const blob = new Blob(chunksRef.current, { type: rec.mimeType || "audio/webm" });
        analyzeBlob(blob, `live-${Date.now()}.webm`);
      };
      recorderRef.current = rec;
      rec.start(250);
      setRecording(true);
    } catch {
      setError("Microphone access denied or unavailable");
    }
  };

  const stopRecord = () => {
    recorderRef.current?.stop();
    setRecording(false);
  };

  const status = report?.status;
  const color = STATUS_COLOR[status] || "text-zinc-300";

  return (
    <div className="flex h-full min-h-0 flex-col bg-night">
      <header className="border-b border-white/10 bg-[#0d0d0f]/90 px-4 py-3 lg:px-6">
        <div className="flex items-center gap-2">
          <Volume2 size={18} className="text-zinc-300" />
          <h1 className="text-lg font-medium text-white">VoiceGuard</h1>
        </div>
        <p className="mt-1 max-w-2xl text-xs text-zinc-500">
          MFCC-GNB XtractNet: MFCC extraction → Gaussian Naive Bayes refinement → non-negative factorization → clone detection.
        </p>
      </header>
      <ModuleNav />
      <main className="mx-auto grid w-full max-w-5xl flex-1 gap-5 overflow-auto p-4 sm:p-6 lg:grid-cols-2">
        <section className="panel flex flex-col gap-4 p-5">
          <h2 className="text-sm font-medium text-zinc-200">Submit audio</h2>
          <div className="flex flex-wrap gap-2">
            <button
              type="button"
              disabled={busy || recording}
              onClick={() => inputRef.current?.click()}
              className="btn-ghost flex items-center gap-1.5"
            >
              <Upload size={14} /> Drop voice file
            </button>
            <input
              ref={inputRef}
              type="file"
              accept="audio/*"
              className="hidden"
              onChange={(e) => {
                const f = e.target.files?.[0];
                onFile(f);
                e.target.value = "";
              }}
            />
            {!recording ? (
              <button type="button" disabled={busy} onClick={startRecord} className="btn-primary flex items-center gap-1.5">
                <Mic size={14} /> Record live
              </button>
            ) : (
              <button type="button" onClick={stopRecord} className="btn-ghost flex items-center gap-1.5 text-alert">
                <Square size={14} /> Stop &amp; analyze
              </button>
            )}
          </div>
          <p className="text-[11px] leading-relaxed text-zinc-500">
            WAV, MP3, M4A, WebM, FLAC · aim for 3–15 s of clear speech. Live capture uses your browser microphone.
          </p>
          {busy ? <p className="font-mono text-[11px] text-caution">Analyzing micro-prosody…</p> : null}
          {error ? <p className="font-mono text-[11px] text-alert">{error}</p> : null}
        </section>

        <section className="panel p-5">
          <h2 className="mb-3 text-sm font-medium text-zinc-200">Forensic readout</h2>
          {!report ? (
            <p className="text-sm text-zinc-500">Upload or record to see authenticity verdict.</p>
          ) : (
            <div className="space-y-3">
              <div className={`font-mono text-2xl font-semibold ${color}`}>{status}</div>
              <motionStats report={report} />
              <ul className="space-y-1 font-mono text-[10px] text-zinc-500">
                {(report.notes || []).map((n) => (
                  <li key={n}>• {n}</li>
                ))}
              </ul>
            </div>
          )}
        </section>
      </main>
    </div>
  );
}

function motionStats({ report }) {
  const sig = report.signals || {};
  const rows = [
    ["Engine", report.engine || "MFCC-GNB-XtractNet"],
    ["Synthetic score", `${Math.round((report.synthetic_score || 0) * 100)}%`],
    ["XtractNet P(synthetic)", `${Math.round((sig.xtractnet_synthetic_prob || 0) * 100)}%`],
    ["Human likelihood", `${Math.round((report.human_score || 0) * 100)}%`],
    ["Duration", `${sig.duration_sec ?? "—"}s`],
    ["MFCC dim", sig.mfcc_feature_dim ?? "—"],
    ["NMF components", sig.nmf_components ?? "—"],
  ];
  return (
    <div className="panel-inset space-y-1.5 p-3">
      {rows.map(([k, v]) => (
        <div key={k} className="flex justify-between font-mono text-[11px]">
          <span className="text-zinc-500">{k}</span>
          <span className="text-zinc-200">{v}</span>
        </div>
      ))}
    </div>
  );
}