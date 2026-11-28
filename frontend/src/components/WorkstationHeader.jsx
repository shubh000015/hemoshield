import { Link } from "react-router-dom";

export default function WorkstationHeader({ connected, policy, sessionId, verdict }) {
  const v = verdict?.status;
  const dot =
    v === "AUTHENTIC" ? "bg-verified status-pulse" : v === "DEEPFAKE" ? "bg-alert" : connected ? "bg-white/40" : "bg-zinc-600";
  return (
    <header className="sticky top-0 z-40 w-full border-b border-white/10 bg-[#0d0d0f]/90 backdrop-blur-md">
      <div className="flex items-center justify-between px-4 py-2.5 lg:px-6">
        <div className="flex items-center gap-4">
          <div className="flex items-center gap-2">
            <span className={`h-1.5 w-1.5 rounded-full ${dot}`} />
            <Link to="/" className="text-xl font-medium tracking-tight text-white hover:text-zinc-200">
              HemoShield
            </Link>
          </div>
          <span className="hidden h-3.5 w-px bg-white/10 sm:block" />
          <div className="hidden items-center gap-2 rounded-md border border-white/10 bg-white/[0.03] px-2.5 py-1 text-xs sm:flex">
            <span className="text-zinc-500">Policy</span>
            <span className="font-mono text-zinc-200">{policy?.toUpperCase() || "DEMO"}</span>
          </div>
          {sessionId ? (
            <span className="hidden font-mono text-[10px] text-zinc-500 lg:inline">SESSION {sessionId.slice(0, 8)}</span>
          ) : null}
        </div>
        <div className="flex items-center gap-3 font-mono text-[10px] text-zinc-400">
          <span>{connected ? "ENGINE ONLINE" : "ENGINE OFFLINE"}</span>
          <span className="hidden text-zinc-500 md:inline">POS · PAD · FUSION</span>
          <Link to="/" className="btn-ghost hidden py-1 sm:inline-flex">
            Home
          </Link>
        </div>
      </div>
    </header>
  );
}