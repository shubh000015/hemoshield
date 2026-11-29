import { useState } from "react";
import { Link } from "react-router-dom";
import ModuleChrome from "../components/ModuleChrome.jsx";

const TAB = { url: "url", qr: "qr", file: "file" };

const TAB_META = {
  [TAB.url]: { label: "01 URL Intelligence", icon: "link" },
  [TAB.qr]: { label: "02 QR Forensics", icon: "qr_code_2" },
  [TAB.file]: { label: "03 File Intelligence", icon: "draft" },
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
  UNVERIFIED: { border: "border-verified/30", title: "text-verified", badge: "Low Risk" },
};

const SOURCE_LABELS = {
  urlhaus: "Urlhaus",
  google_safe_browsing: "Google Safe Browsing",
  phishtank: "Phishtank",
  live_probe: "Live Probe",
  abuse_ch: "Abuse.ch",
};

function formatSourceStatus(s) {
  if (!s.available) {
    const st = (s.status || "").toLowerCase();
    const hint = (s.hint || "").toLowerCase();
    if (st.includes("auth") || hint.includes("auth") || hint.includes("api key")) return { text: "Auth Required", tone: "muted" };
    if (st.includes("missing") || hint.includes("not configured") || hint.includes("gsb")) {
      return { text: "Not Configured", tone: "muted" };
    }
    return { text: s.hint || s.status || "Unavailable", tone: "muted" };
  }
  if (s.id === "live_probe") {
    return s.status === "ok"
      ? { text: "Page Check Complete", tone: "ok" }
      : { text: s.status || "Probe", tone: "muted" };
  }
  if (s.malicious || s.listed) {
    return { text: s.label || "Threat match", tone: "bad" };
  }
  return { text: s.label || "Clear", tone: "ok" };
}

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

  const assetLabel =
    result?.target ||
    (tab === TAB.url ? url.trim() || "Enter target URL below" : TAB_META[tab].label.replace(/^\d+\s/, ""));

  const newInvestigationBtn = (
    <button type="button" onClick={reset} className="btn-primary flex items-center gap-1.5 !px-4 !py-1.5 text-xs">
      <span className="material-symbols-outlined text-base">add</span>
      <span>New Investigation</span>
    </button>
  );

  return (
    <div className="flex min-h-screen flex-col bg-night text-paper">
      <ModuleChrome rightAction={newInvestigationBtn} />

      <main className="mx-auto w-full max-w-5xl flex-1 space-y-6 overflow-auto px-4 py-8 sm:px-8">
        <section className="space-y-2">
          <h1 className="brand-serif text-5xl font-normal tracking-tight text-paper sm:text-[3.25rem]">Threat Lens</h1>
          <p className="max-w-2xl text-sm font-light leading-relaxed text-muted sm:text-[15px]">
            Investigate suspicious links, websites, source code, and files through botanical telemetry threat analysis
            backed by cryptographic attestation.
          </p>
        </section>

        <div className="flex flex-wrap gap-2 text-sm">
          {Object.entries(TAB_META).map(([key, meta]) => (
            <button
              key={key}
              type="button"
              onClick={() => {
                setTab(key);
                setResult(null);
                setError("");
              }}
              className={`whitespace-nowrap rounded-full px-4 py-2 transition ${
                tab === key
                  ? "bg-paper text-ink shadow-sm"
                  : "border border-line bg-card text-muted hover:bg-card-elevated hover:text-paper"
              }`}
            >
              {meta.label}
            </button>
          ))}
        </div>

        <section className="panel space-y-5 rounded-2xl p-6 sm:p-7">
          <div className="space-y-1">
            <h2 className="text-lg font-medium text-paper">Analysing digital asset:</h2>
            <p className="font-mono text-sm text-tech">{assetLabel}</p>
          </div>

          {tab === TAB.url ? (
            <div className="flex flex-col gap-3 sm:flex-row sm:items-stretch">
              <input
                type="url"
                value={url}
                onChange={(e) => setUrl(e.target.value)}
                placeholder="https://login-example.secure-portal.top/login"
                className="flex-1 rounded-xl border border-line bg-card-subtle px-4 py-3 font-mono text-sm text-paper outline-none placeholder:text-muted focus:border-tech/50"
              />
              <button type="button" disabled={busy || !url.trim()} onClick={runUrl} className="btn-primary shrink-0 sm:min-w-[140px]">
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
            <>
              <div className={`rounded-2xl border ${banner.border} bg-card-subtle p-5 sm:p-6`}>
                <div className="flex flex-col justify-between gap-5 md:flex-row md:items-center">
                  <div className="space-y-2">
                    <div className="flex flex-wrap items-center gap-2.5">
                      <span className={`font-mono text-base font-medium uppercase tracking-wide ${banner.title}`}>
                        {status?.replaceAll("_", " ") || "VERDICT"}
                      </span>
                      <span
                        className={`rounded-full border border-current/25 px-2.5 py-0.5 font-mono text-[10px] uppercase ${banner.title}`}
                      >
                        {banner.badge}
                      </span>
                    </div>
                    {result.verdict_summary ? (
                      <p className="max-w-xl text-sm font-light leading-relaxed text-paper/85">{result.verdict_summary}</p>
                    ) : null}
                  </div>
                  <div className="flex items-center gap-8 border-t border-line pt-4 md:border-l md:border-t-0 md:pl-8 md:pt-0">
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

              {result.sources?.length ? (
                <div className="space-y-3 rounded-2xl border border-line bg-card-subtle p-5">
                  <p className="text-sm font-medium text-paper">Source checks</p>
                  <ul className="divide-y divide-line">
                    {result.sources.map((s) => {
                      const { text, tone } = formatSourceStatus(s);
                      const statusClass =
                        tone === "ok" ? "text-verified" : tone === "bad" ? "text-suspicious" : "text-muted";
                      return (
                        <li key={s.id} className="flex items-center justify-between gap-4 py-2.5 first:pt-0 last:pb-0">
                          <span className="text-sm text-paper">{SOURCE_LABELS[s.id] || s.id}</span>
                          <span className={`font-mono text-xs ${statusClass}`}>{text}</span>
                        </li>
                      );
                    })}
                  </ul>
                </div>
              ) : null}

              {result.payloads?.length ? (
                <p className="break-all font-mono text-xs text-tech">{result.payloads[0]}</p>
              ) : null}
            </>
          ) : null}
        </section>

        <p className="pb-6 text-center text-sm">
          <Link to="/" className="text-tech hover:text-paper">
            ← Back to Hemoshield home
          </Link>
        </p>
      </main>
    </div>
  );
}