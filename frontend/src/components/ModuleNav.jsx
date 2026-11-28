import { Link, useLocation } from "react-router-dom";

const MODULES = [
  { path: "/verify", label: "Deepfake Detection", short: "Liveness" },
  { path: "/voice", label: "Voice Intelligence", short: "Voice" },
  { path: "/threat", label: "Threat Lens", short: "Threat" },
];

export default function ModuleNav() {
  const { pathname } = useLocation();
  return (
    <nav className="flex flex-wrap items-center gap-2 border-b border-line bg-night/95 px-4 py-2.5 lg:px-6">
      {MODULES.map((m) => {
        const active = pathname === m.path;
        return (
          <Link
            key={m.path}
            to={m.path}
            className={`rounded-full px-3.5 py-1.5 text-xs font-medium transition ${
              active
                ? "border border-tech/40 bg-tech/15 text-paper"
                : "border border-transparent text-muted hover:border-line-strong hover:bg-card-elevated hover:text-paper"
            }`}
          >
            <span className="hidden sm:inline">{m.label}</span>
            <span className="sm:hidden">{m.short}</span>
          </Link>
        );
      })}
      <Link
        to="/"
        className="ml-auto text-xs text-muted transition hover:text-paper"
      >
        Home
      </Link>
    </nav>
  );
}