import { Link } from "react-router-dom";

export default function WorkstationHeader({ connected, policy, sessionId, verdict }) {
  const v = verdict?.status;
  const dot =
    v === "AUTHENTIC" ? "bg-verified status-pulse" : v === "DEEPFAKE" ? "bg-alert" : connected ? "bg-tech" : "bg-muted";
  return (
    <header
      className="sticky top-0 z-40 w-full border-b backdrop-blur-md"
      style={{ backgroundColor: "rgba(15, 17, 13, 0.92)", borderBottomColor: "rgba(240, 229, 200, 0.12)" }}
    >
      <div className="flex items-center justify-between px-4 py-2.5 lg:px-6">
        <div className="flex items-center gap-4">
          <div className="flex items-center gap-2.5">
            <span className={`h-1.5 w-1.5 rounded-full ${dot}`} />
            <Link to="/" className="brand-serif text-xl tracking-tight text-paper hover:text-dots sm:text-2xl">
              Deepfake detection
            </Link>
          </div>
          <span className="hidden h-3.5 w-px sm:block" style={{ backgroundColor: "rgba(240, 229, 200, 0.12)" }} />
          <div className="hidden items-center gap-2 rounded-md border px-2.5 py-1 text-xs sm:flex" style={{ borderColor: "rgba(201, 212, 184, 0.2)", backgroundColor: "rgba(20, 23, 18, 0.6)" }}>
            <span className="text-muted">Policy</span>
            <span className="font-mono text-paper">{policy?.toUpperCase() || "DEMO"}</span>
          </div>
          {sessionId ? (
            <span className="hidden font-mono text-[10px] text-muted lg:inline">SESSION {sessionId.slice(0, 8)}</span>
          ) : null}
        </div>
        <div className="flex items-center gap-3 font-mono text-[10px] text-muted">
          <span>{connected ? "ENGINE ONLINE" : "ENGINE OFFLINE"}</span>
          <Link to="/" className="btn-ghost hidden py-1 sm:inline-flex">
            Home
          </Link>
        </div>
      </div>
    </header>
  );
}