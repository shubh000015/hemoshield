import { Link, useLocation } from "react-router-dom";

const MODULES = [
  { path: "/verify", label: "Liveness" },
  { path: "/voice", label: "VoiceGuard" },
  { path: "/threat", label: "Threat Lens" },
];

export default function ModuleNav() {
  const { pathname } = useLocation();
  return (
    <nav className="flex flex-wrap gap-2 border-b border-white/10 bg-[#0a0a0c]/80 px-4 py-2 lg:px-6">
      {MODULES.map((m) => {
        const active = pathname === m.path;
        return (
          <Link
            key={m.path}
            to={m.path}
            className={`rounded border px-3 py-1.5 font-mono text-[10px] tracking-wide transition ${
              active
                ? "border-verified/50 bg-verified/10 text-verified"
                : "border-white/10 text-zinc-500 hover:border-white/20 hover:text-zinc-200"
            }`}
          >
            {m.label}
          </Link>
        );
      })}
      <Link to="/" className="ml-auto font-mono text-[10px] text-zinc-600 hover:text-zinc-300">
        Home
      </Link>
    </nav>
  );
}