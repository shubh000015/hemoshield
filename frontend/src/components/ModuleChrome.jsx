import { Link } from "react-router-dom";
import ModuleNav from "./ModuleNav.jsx";

/**
 * Shared top chrome: Hemoshield brand, optional meta/actions, module tabs.
 */
export default function ModuleChrome({ meta, rightAction }) {
  return (
    <header className="sticky top-0 z-50 border-b border-line bg-night/90 backdrop-blur-md">
      <div className="flex flex-wrap items-center justify-between gap-3 px-4 py-3 sm:px-8">
        <div className="flex min-w-0 flex-wrap items-center gap-3 sm:gap-5">
          <Link to="/" className="brand-serif text-2xl tracking-tight text-paper hover:text-dots sm:text-[1.65rem]">
            Hemoshield
          </Link>
          {meta ? <div className="flex flex-wrap items-center gap-2 sm:gap-3">{meta}</div> : null}
        </div>
        {rightAction ? <div className="shrink-0">{rightAction}</div> : null}
      </div>
      <ModuleNav />
    </header>
  );
}