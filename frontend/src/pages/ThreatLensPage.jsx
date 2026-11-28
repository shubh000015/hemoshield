import { useState } from "react";
import { Link } from "react-router-dom";
import ModuleNav from "../components/ModuleNav.jsx";

const TAB = { url: "url", qr: "qr", file: "file" };

const TAB_META = {
  [TAB.url]: { label: "01 URL Intelligence", icon: "link", channel: "url" },
  [TAB.qr]: { label: "02 QR Forensics", icon: "qr_code_2", channel: "web" },
  [TAB.file]: { label: "04 File Intelligence", icon: "draft", channel: "file" },
};

const STATUS_COLOR = {
  CLEAN: "text-verified",
  UNVERIFIED: "text-muted",
  LOW_RISK: "text-verified",
  UNKNOWN: "text-inconclusive",
  SUSPICIOUS: "text-inconclusive",
  MALICIOUS: "text-suspicious",
  INCONCLUSIVE: "text-muted",
};

const BANNER_STYLE = {
  MALICIOUS: { border: "border-suspicious/30", title: "text-suspicious", badge: "Critical Impact" },
  SUSPICIOUS: { border: "border-inconclusive/30", title: "text-inconclusive", badge: "Elevated" },
  CLEAN: { border: "border-verified/30", title: "text-verified", badge: "Low Risk" },
  LOW_RISK: { border: "border-verified/30", title: "text-verified", badge: "Low Risk" },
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
  const color = STATUS_COLOR[status] || "text-paper";
  const banner = BANNER_STYLE[status] || BANNER_STYLE.SUSPICIOUS;

  const reset = () => {
    setResult(null);
    setError("");
    setUrl("");
  };

  return (
    <div className="flex min-h-screen flex-col bg-night text-paper">
      <header className="sticky top-0 z-50 flex items-center justify-between border-b border-line bg-night/85 px-6 py-3.5 backdrop-blur-md sm:px-8">
        <div className="flex items-center gap-6">
          <span className="brand-serif text-2xl tracking-tight text-paper sm:text-3xl">Threat Lens</span>
        </div>
        <button type="button" onClick={reset} className="btn-primary flex items-center gap-1.5 !py-1.5 !px-4 text-xs">
          <span className="material-symbols-outlined text-base">add</span>
          <span>New Investigation</span>
        </button>
      </header>
      <ModuleNav />

      <main className="mx-auto w-full max-w-7xl flex-1 space-y-8 overflow-auto px-4 py-8 sm:px-6 lg:px-8">
        <section className="flex flex-col justify-between gap-6 border-b border-line pb-6 md:flex-row md:items-end">
          <div className="space-y-2.5">
            <h1 className="brand-serif text-5xl font-normal tracking-tight text-paper sm:text-6xl">Threat Lens</h1>
            <p className="max-w-2xl text-sm font-light leading-relaxed text-paper/70 sm:text-base">
              Investigate suspicious links, websites, source code, and files through botanical telemetry threat analysis
              backed by cryptographic attestation.
            </p>
          </div>
        </section>

        <section className="space-y-4">
          <div className="flex items-center gap-2 overflow-x-auto pb-1 text-xs font-medium">
            {Object.entries(TAB_META).map(([key, meta]) => (
              <button
                key={key}
                type="button"
                onClick={() => {
                  setTab(key);
                  setResult(null);
                  setError("");
                }}
                className={`whitespace-nowrap rounded-full border px-4 py-2 transition ${
                  tab === key
                    ? "border-transparent bg-paper text-ink shadow"
                    : "border-line bg-card text-muted hover:bg-card-elevated hover:text-paper"
                }`}
              >
                {meta.label}
              </button>
            ))}
          </div>
        </section>

        <section className="panel space-y-6 rounded-3xl p-6 sm:p-7">
          <div className="flex flex-col justify-between gap-4 border-b border-line pb-5 md:flex-row md:items-center">
            <div>
              <h2 className="text-base font-medium text-paper sm:text-lg">Analysing digital asset:</h2>
              <p className="mt-1 font-mono text-xs text-tech sm:text-sm">
                {tab === TAB.url ? url || "Enter target URL below" : `Channel: ${TAB_META[tab].label}`}
              </p>
            </div>
          </div>

          {tab === TAB.url ? (
            <div className="flex flex-col gap-3 sm:flex-row">
              <input
                type="url"
                value={url}
                onChange={(e) => setUrl(e.target.value)}
                placeholder="https://login-example.secure-portal.top/login"
                className="flex-1 rounded-xl border border-line bg-card-subtle px-4 py-3 font-mono text-xs text-paper outline-none focus:border-tech/50"
              />
              <button type="button" disabled={busy || !url.trim()} onClick={runUrl} className="btn-primary shrink-0">
                Run Pipeline
              </button>
            </div>
          ) : (
            <label className="flex cursor-pointer flex-col items-center justify-center gap-3 rounded-2xl border border-dashed border-line bg-card-subtle px-6 py-12 text-center transition hover:border-tech/50">
              <span className="material-symbols-outlined text-3xl text-tech">{TAB_META[tab].icon}</span>
              <span className="text-sm text-paper">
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

          {busy ? (
            <p className="flex items-center gap-2 font-mono text-[11px] text-tech">
              <span className="h-2 w-2 animate-pulse rounded-full bg-tech" />
              Querying threat feeds and running live page probe…
            </p>
          ) : null}
          {error ? <p className="font-mono text-[11px] text-suspicious">{error}</p> : null}

          {result ? (
            <div className={`rounded-2xl border ${banner.border} bg-card-subtle p-5 sm:p-6`}>
              <div className="flex flex-col justify-between gap-5 md:flex-row md:items-center">
                <div className="space-y-1.5">
                  <div className="flex flex-wrap items-center gap-2.5">
                    <span className={`font-mono text-sm font-medium tracking-wide sm:text-base ${banner.title}`}>
                      {status?.replaceAll("_", " ") || "VERDICT"}
                    </span>
                    <span
                      className={`rounded-full border px-2 py-0.5 font-mono text-[10px] uppercase ${banner.title} border-current/20 bg-current/10`}
                    >
                      {banner.badge}
                    </span>
                  </div>
                  {result.verdict_summary ? (
                    <p className="max-w-2xl text-sm font-light text-paper/90">{result.verdict_summary}</p>
                  ) : null}
                </div>
                <div className="flex items-center gap-6 border-t border-line pt-4 md:border-l md:border-t-0 md:pl-8 md:pt-0">
                  <div className="text-center">
                    <span className="block font-mono text-[10px] uppercase text-muted">Risk Score</span>
                    <span className={`font-mono text-3xl font-normal sm:text-4xl ${color}`}>
                      {Math.round((result.risk_score || 0) * 100)}
                      <span className="text-xs font-normal text-muted">/100</span>
                    </span>
                  </div>
                  {result.confidence != null ? (
                    <div className="text-center">
                      <span className="block font-mono text-[10px] uppercase text-muted">Confidence</span>
                      <span className="font-mono text-3xl font-normal text-paper sm:text-4xl">
                        {Math.round(result.confidence * 100)}
                        <span className="text-xs font-normal text-muted">%</span>
                      </span>
                    </div>
                  ) : null}
                </div>
              </div>
            </div>
          ) : null}

          {result ? (
            <div className="space-y-3">
              {result.target ? (
                <p className="break-all font-mono text-[10px] text-muted">{result.target}</p>
              ) : null}
              {result.sha256 ? (
                <p className="truncate font-mono text-[10px] text-muted">SHA256 {result.sha256.slice(0, 24)}…</p>
              ) : null}
              {result.payloads?.length ? (
                <div className="rounded-lg border border-white/5 bg-black/40 p-3 font-mono text-[10px] text-muted">
                  <p className="text-paper/80">QR payloads</p>
                  {result.payloads.map((p, i) => (
                    <div key={i} className="mt-1 break-all text-paper">
                      {p}
                    </div>
                  ))}
                </div>
              ) : null}
              {result.notes?.length ? (
                <ul className="font-mono text-[10px] text-muted">
                  {result.notes
                    .filter((n) => !n.includes("ABUSE_CH") && n !== "urlhaus_intel_ok")
                    .map((n) => (
                      <li key={n}>• {n}</li>
                    ))}
                </ul>
              ) : null}
              {result.reasons?.length ? (
                <ul className="font-mono text-[10px] text-muted">
                  {result.reasons.map((r) => (
                    <li key={r}>• {r.replaceAll("_", " ")}</li>
                  ))}
                </ul>
              ) : null}
              {result.sources?.length ? (
                <div className="space-y-2 rounded-lg border border-white/5 bg-black/40 p-3 font-mono text-[10px] text-muted">
                  <p className="text-paper/80">Reputation sources</p>
                  {result.sources.map((s) => (
                    <div key={s.id} className="flex flex-wrap gap-2">
                      <span className="text-paper">{s.id}</span>
                      <span>—</span>
                      <span>
                        {!s.available
                          ? s.status || s.hint || "unavailable"
                          : s.id === "live_probe"
                            ? s.status === "ok"
                              ? `title: ${(s.page_title || "n/a").slice(0, 48)}`
                              : s.status
                            : s.malicious
                              ? "threat match"
                              : s.listed
                                ? s.label || "listed"
                                : s.label || "clear"}
                      </span>
                    </div>
                  ))}
                </div>
              ) : null}
              {result.intel?.final_url && result.intel.final_url !== result.target ? (
                <p className="font-mono text-[10px] text-inconclusive">Lands on: {result.intel.final_url}</p>
              ) : null}
              {result.url_scans?.map((u, i) => (
                <div key={i} className="rounded-lg border border-white/5 bg-black/40 p-2 font-mono text-[10px] text-muted">
                  {u.target} → {u.status} ({Math.round((u.risk_score || 0) * 100)}%)
                </div>
              ))}
            </div>
          ) : null}
        </section>

        <p className="pb-8 text-center text-xs text-muted">
          <Link to="/" className="text-tech hover:text-paper">
            ← Back to HemoShield home
          </Link>
        </p>
      </main>
    </div>
  );
}