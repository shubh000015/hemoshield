import ModuleChrome from "./ModuleChrome.jsx";

export default function WorkstationHeader({ connected, policy, sessionId, verdict }) {
  const v = verdict?.status;
  const dot =
    v === "AUTHENTIC" ? "bg-verified status-pulse" : v === "DEEPFAKE" ? "bg-alert" : connected ? "bg-tech" : "bg-muted";

  const meta = (
    <>
      <span className={`hidden h-1.5 w-1.5 rounded-full sm:inline-block ${dot}`} />
      <div
        className="hidden items-center gap-2 rounded-md border px-2.5 py-1 text-xs sm:flex"
        style={{ borderColor: "rgba(201, 212, 184, 0.2)", backgroundColor: "rgba(20, 23, 18, 0.6)" }}
      >
        <span className="text-muted">Policy</span>
        <span className="font-mono text-paper">{policy?.toUpperCase() || "DEMO"}</span>
      </div>
      {sessionId ? (
        <span className="hidden font-mono text-[11px] text-muted lg:inline">SESSION {sessionId.slice(0, 8)}</span>
      ) : null}
    </>
  );

  const right = (
    <span className="font-mono text-[11px] text-muted">{connected ? "ENGINE ONLINE" : "ENGINE OFFLINE"}</span>
  );

  return <ModuleChrome meta={meta} rightAction={right} />;
}