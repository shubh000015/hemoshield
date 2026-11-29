import { Link, useLocation } from "react-router-dom";

const MODULES = [
  { path: "/verify", label: "Deepfake Detection" },
  { path: "/voice", label: "Voice Intelligence" },
  { path: "/threat", label: "Threat Lens" },
];

export default function ModuleNav() {
  const { pathname } = useLocation();
  return (
    <nav className="flex flex-wrap items-center gap-2 border-t border-line/80 px-4 py-2.5 sm:px-8">
      {MODULES.map((m) => {
        const active = pathname === m.path;
        return (
          <Link
            key={m.path}
            to={m.path}
            className={`rounded-full px-4 py-1.5 text-sm font-normal transition ${
              active
                ? "border border-white/12 bg-card-elevated text-paper shadow-sm"
                : "text-muted hover:text-paper/90"
            }`}
          >
            {m.label}
          </Link>
        );
      })}
    </nav>
  );
}