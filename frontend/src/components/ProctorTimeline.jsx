export default function ProctorTimeline({ events }) {
  if (!events?.length) return null;
  return (
    <div className="rounded-sm border border-line bg-panel p-3">
      <div className="mb-2 font-mono text-[10px] tracking-[0.28em] text-mute">PROCTOR TIMELINE</div>
      <ul className="max-h-32 space-y-1 overflow-auto font-mono text-[10px] text-slate-400">
        {events.slice(-12).reverse().map((e, i) => (
          <li key={i}>
            <span className="text-mute">{e.t?.toFixed?.(1) ?? "—"}s</span>
            <span className="ml-2 text-slate-200">{e.kind}</span>
            {e.status ? <span className="ml-2 text-warn">{e.status}</span> : null}
            {e.reason ? <span className="ml-1 text-mute">{e.reason}</span> : null}
          </li>
        ))}
      </ul>
    </div>
  );
}