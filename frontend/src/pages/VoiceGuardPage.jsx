import { useCallback, useRef, useState } from "react";
import { Link } from "react-router-dom";
import ModuleNav from "../components/ModuleNav.jsx";

const STATUS_COLOR = {
  AUTHENTIC: "text-verified",
  SYNTHETIC: "text-suspicious",
  INCONCLUSIVE: "text-inconclusive",
};

export default function VoiceGuardPage() {
  const [report, setReport] = useState(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [recording, setRecording] = useState(false);
  const [fileLabel, setFileLabel] = useState("");
  const recorderRef = useRef(null);
  const chunksRef = useRef([]);
  const inputRef = useRef(null);

  const analyzeBlob = useCallback(async (blob, name) => {
    setBusy(true);
    setError("");
    setReport(null);
    setFileLabel(name);
    try {
      const fd = new FormData();
      fd.append("file", blob, name);
      const res = await fetch("/voice/analyze", { method: "POST", body: fd });
      const text = await res.text();
      let body;
      try {
        body = JSON.parse(text);
      } catch {
        throw new Error(res.ok ? "bad_response" : `Engine offline (${res.status}) — start backend on port 8000`);
      }
      if (!res.ok) {
        const msg = body.detail || body.error || "analysis_failed";
        throw new Error(typeof msg === "string" ? msg : body.error);
      }
      if (body.error && !body.status) throw new Error(body.detail || body.error);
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
        analyzeBlob(blob, `live_mic_buffer_${Date.now()}.webm`);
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
  const color = STATUS_COLOR[status] || "text-paper";

  return (
    <div className="flex min-h-screen flex-col bg-night text-paper">
      <header className="sticky top-0 z-50 border-b border-line bg-night/80 backdrop-blur-xl">
        <div className="flex h-14 w-full items-center justify-between px-4 lg:px-10">
          <Link to="/" className="brand-serif text-[26px] leading-none text-paper">
            Hemo<span className="text-dots">shield</span>
          </Link>
          <span className="text-xs uppercase tracking-wider text-muted">Voice Intelligence</span>
        </div>
      </header>
      <ModuleNav />
      <main className="mx-auto w-full max-w-7xl flex-1 overflow-auto px-4 py-6 lg:px-10">
        <div className="mb-6 max-w-2xl space-y-1">
          <h1 className="text-3xl font-normal tracking-tight text-paper">Voice Intelligence</h1>
          <p className="text-sm text-muted">
            Detect synthetic speech, voice cloning, and audio manipulation through acoustic authenticity analysis and
            neural vocoder fingerprinting.
          </p>
        </div>

        <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
          <section className="panel flex flex-col justify-between p-6">
            <div className="space-y-4">
              <div className="flex items-center gap-3">
                <div className="flex h-10 w-10 items-center justify-center rounded-lg border border-tech/30 bg-tech/10 text-tech">
                  <span className="material-symbols-outlined text-[20px]">audio_file</span>
                </div>
                <h2 className="text-lg font-normal text-paper">Upload Audio</h2>
              </div>
              <label className="relative flex cursor-pointer flex-col items-center justify-center rounded-lg border border-dashed border-white/15 bg-night/60 p-6 text-center transition hover:border-tech/70">
                <input
                  ref={inputRef}
                  type="file"
                  accept=".wav,.mp3,.m4a,.webm,audio/*"
                  className="absolute inset-0 z-10 cursor-pointer opacity-0"
                  disabled={busy || recording}
                  onChange={(e) => {
                    const f = e.target.files?.[0];
                    onFile(f);
                    e.target.value = "";
                  }}
                />
                <div className="mb-3 flex h-10 w-10 items-center justify-center rounded-full bg-card-elevated">
                  <span className="material-symbols-outlined text-[22px] text-tech">cloud_upload</span>
                </div>
                <p className="text-sm font-medium text-paper">Drop your audio file here</p>
                <p className="mt-0.5 text-xs text-muted">
                  or <span className="text-tech underline decoration-tech/40 underline-offset-2">browse files</span>
                </p>
              </label>
              {fileLabel ? (
                <p className="font-mono text-xs text-tech">{fileLabel}</p>
              ) : null}
            </div>
            <div className="mt-6 flex justify-end border-t border-white/5 pt-4">
              <button
                type="button"
                disabled={busy || recording}
                onClick={() => inputRef.current?.click()}
                className="btn-primary flex items-center gap-2"
              >
                <span>Analyse Audio</span>
                <span className="material-symbols-outlined text-base">arrow_forward</span>
              </button>
            </div>
          </section>

          <section className="panel flex flex-col justify-between p-6">
            <div className="space-y-4">
              <div className="flex items-center gap-3">
                <div className="flex h-10 w-10 items-center justify-center rounded-lg border border-tech/30 bg-tech/10 text-tech">
                  <span className="material-symbols-outlined text-[20px]">mic</span>
                </div>
                <h2 className="text-lg font-normal text-paper">Record Live</h2>
              </div>
              <div className="relative flex min-h-[220px] flex-col items-center justify-center rounded-lg border border-white/10 bg-night/80 p-5 text-center">
                {recording ? (
                  <div className="pointer-events-none absolute h-36 w-36 animate-ping rounded-full bg-tech/15" />
                ) : null}
                <button
                  type="button"
                  disabled={busy}
                  onClick={recording ? stopRecord : startRecord}
                  className="relative z-10 flex h-16 w-16 items-center justify-center rounded-full border border-white/15 bg-card-elevated transition hover:border-tech"
                >
                  <span className="material-symbols-outlined text-[28px] text-tech">
                    {recording ? "stop" : "mic"}
                  </span>
                </button>
                <p className="mt-4 font-mono text-sm text-muted">
                  {recording ? "Recording… tap stop to analyse" : "Tap mic to capture 3–15 s of speech"}
                </p>
              </div>
            </div>
            <div className="mt-6 flex justify-end border-t border-white/5 pt-4">
              {!recording ? (
                <button type="button" disabled={busy} onClick={startRecord} className="btn-primary flex items-center gap-2">
                  <span>Analyse Recording</span>
                  <span className="material-symbols-outlined text-base">arrow_forward</span>
                </button>
              ) : (
                <button type="button" onClick={stopRecord} className="btn-primary flex items-center gap-2">
                  <span>Stop &amp; Analyse</span>
                  <span className="material-symbols-outlined text-base">stop</span>
                </button>
              )}
            </div>
          </section>
        </div>

        {(busy || error || report) && (
          <section className="panel mt-6 p-6">
            <h2 className="mb-3 text-sm font-medium text-paper">Audio Forensics Pipeline</h2>
            {busy ? (
              <p className="flex items-center gap-2 font-mono text-xs text-tech">
                <span className="h-2 w-2 animate-pulse rounded-full bg-tech" />
                Examining micro-prosody and vocoder artifacts…
              </p>
            ) : null}
            {error ? <p className="font-mono text-xs text-suspicious">{error}</p> : null}
            {report ? (
              <div className="space-y-4">
                <div className={`font-mono text-2xl font-semibold ${color}`}>{status}</div>
                <MotionStats report={report} />
                <ul className="space-y-1 font-mono text-[10px] text-muted">
                  {(report.notes || []).map((n) => (
                    <li key={n}>• {n}</li>
                  ))}
                </ul>
              </div>
            ) : null}
          </section>
        )}
      </main>
    </div>
  );
}

function MotionStats({ report }) {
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
    <div className="space-y-1.5 rounded-lg border border-white/5 bg-black/40 p-3">
      {rows.map(([k, v]) => (
        <div key={k} className="flex justify-between font-mono text-[11px]">
          <span className="text-muted">{k}</span>
          <span className="text-paper">{v}</span>
        </div>
      ))}
    </div>
  );
}