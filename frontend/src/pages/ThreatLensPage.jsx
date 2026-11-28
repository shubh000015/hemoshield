import { useState } from "react";
import { FileSearch, Link2, QrCode, ShieldAlert } from "lucide-react";
import ModuleNav from "../components/ModuleNav.jsx";

const TAB = { url: "url", qr: "qr", file: "file" };

const STATUS_COLOR = {
  CLEAN: "text-verified",
  UNKNOWN: "text-caution",
  SUSPICIOUS: "text-caution",
  MALICIOUS: "text-alert",
  INCONCLUSIVE: "text-zinc-400",
};

export default function ThreatLensPage() {
  const [tab, setTab] = useState(TAB.url);
  const [url, setUrl] = useState("");
  const [result, setResult] = useState(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");

  const runUrl = async () => {
    setBusy(true);
    setError("");
    setResult(null);
    try {
      const body = new FormData();
      body.append("url", url);
      const res = await fetch("/threat/url", { method: "POST", body });
      const json = await res.json();
      if (!res.ok) throw new Error(json.error || "scan_failed");
      setResult(json);
    } catch (e) {
      setError(e.message || "URL scan failed");
    } finally {
      setBusy(false);
    }
  };

  const runFile = async (file) => {
    if (!file) return;
    setBusy(true);
    setError("");
    setResult(null);
    try {
      const fd = new FormData();
      fd.append("file", file);
      const endpoint = tab === TAB.qr ? "/threat/qr" : "/threat/file";
      const res = await fetch(endpoint, { method: "POST", body: fd });
      const json = await res.json();
      if (!res.ok) throw new Error(json.error || "scan_failed");
      setResult(json);
    } catch (e) {
      setError(e.message || "Scan failed");
    } finally {
      setBusy(false);
    }
  };

  const status = result?.status;
  const color = STATUS_COLOR[status] || "text-zinc-300";

  return (
    <div className="flex h-full min-h-0 flex-col bg-night">
      <header className="border-b border-white/10 bg-[#0d0d0f]/90 px-4 py-3 lg:px-6">
        <div className="flex items-center gap-2">
          <ShieldAlert size={18} className="text-zinc-300" />
          <h1 className="text-lg font-medium text-white">Threat Lens</h1>
        </div>
        <p className="mt-1 max-w-2xl text-xs text-zinc-500">
          Phishing URLs, malicious sites, QR payloads, and file risk — UrlHaus &amp; MalwareBazaar intel where available.
        </p>
      </header>
      <ModuleNav />
      <main className="mx-auto flex w-full max-w-5xl flex-1 flex-col gap-4 overflow-auto p-4 sm:p-6">
        <div className="flex flex-wrap gap-2">
          {[
            [TAB.url, Link2, "Link scan"],
            [TAB.qr, QrCode, "QR image"],
            [TAB.file, FileSearch, "File analysis"],
          ].map(([key, Icon, label]) => (
            <button
              key={key}
              type="button"
              onClick={() => {
                setTab(key);
                setResult(null);
                setError("");
              }}
              className={`btn-ghost flex items-center gap-1.5 ${tab === key ? "!border-verified/40 !text-verified" : ""}`}
            >
              <Icon size={14} /> {label}
            </button>
          ))}
        </div>

        <div className="panel p-5">
          {tab === TAB.url ? (
            <div className="flex flex-col gap-3 sm:flex-row">
              <input
                type="url"
                value={url}
                onChange={(e) => setUrl(e.target.value)}
                placeholder="https://example.com/login"
                className="flex-1 rounded border border-white/10 bg-black/40 px-3 py-2 font-mono text-xs text-zinc-200 outline-none focus:border-verified/40"
              />
              <button type="button" disabled={busy || !url.trim()} onClick={runUrl} className="btn-primary shrink-0 px-5">
                Scan URL
              </button>
            </div>
          ) : (
            <label className="flex cursor-pointer flex-col items-center justify-center gap-2 rounded-lg border border-dashed border-white/15 bg-black/30 px-6 py-10 text-center">
              <span className="text-sm text-zinc-300">
                {tab === TAB.qr ? "Drop QR screenshot (PNG/JPG)" : "Drop any file for entropy + hash intel"}
              </span>
              <input
                type="file"
                className="hidden"
                accept={tab === TAB.qr ? "image/*" : "*/*"}
                onChange={(e) => {
                  runFile(e.target.files?.[0]);
                  e.target.value = "";
                }}
              />
              <span className="btn-ghost text-xs">Choose file</span>
            </label>
          )}
          {busy ? <p className="mt-3 font-mono text-[11px] text-caution">Scanning threat surface…</p> : null}
          {error ? <p className="mt-3 font-mono text-[11px] text-alert">{error}</p> : null}
        </div>

        {result ? (
          <section className="panel space-y-3 p-5">
            <div className={`font-mono text-2xl font-semibold ${color}`}>{status}</div>
            <div className="flex flex-wrap gap-4 font-mono text-[11px] text-zinc-400">
              <span>Risk {Math.round((result.risk_score || 0) * 100)}%</span>
              {result.confidence != null ? <span>Confidence {Math.round(result.confidence * 100)}%</span> : null}
              {result.sha256 ? <span className="truncate">SHA256 {result.sha256.slice(0, 16)}…</span> : null}
            </div>
            {result.target ? (
              <p className="break-all font-mono text-[10px] text-zinc-500">{result.target}</p>
            ) : null}
            {result.payloads?.length ? (
              <div className="panel-inset p-3 font-mono text-[10px] text-zinc-400">
                <p className="text-zinc-500">QR payloads</p>
                {result.payloads.map((p, i) => (
                  <div key={i} className="mt-1 break-all text-zinc-300">
                    {p}
                  </div>
                ))}
              </div>
            ) : null}
            {result.reasons?.length ? (
              <ul className="font-mono text-[10px] text-zinc-500">
                {result.reasons.map((r) => (
                  <li key={r}>• {r.replaceAll("_", " ")}</li>
                ))}
              </ul>
            ) : null}
            {result.url_scans?.length ? (
              <p className="text-xs font-medium text-zinc-400">Nested URL checks</p>
            ) : null}
            {result.url_scans?.map((u, i) => (
              <div key={i} className="panel-inset p-2 font-mono text-[10px] text-zinc-500">
                {u.target} → {u.status} ({Math.round((u.risk_score || 0) * 100)}%)
              </div>
            ))}
            {result.intel ? (
              <div className="panel-inset p-3 font-mono text-[10px] text-zinc-500">
                Intel: {JSON.stringify(result.intel)}
              </div>
            ) : null}
          </section>
        ) : null}
      </main>
    </div>
  );
}