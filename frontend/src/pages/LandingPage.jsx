import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import { Link } from "react-router-dom";
import BotanicalHeroStage from "../landing/BotanicalHeroStage.jsx";
import "../landing/landing.css";

const MODULES = [
  { to: "/verify", label: "Deepfake Detection", icon: "face_retouching_natural", arrow: "arrow_forward" },
  { to: "/voice", label: "Voice Cloning", icon: "record_voice_over", arrow: "arrow_outward" },
  { to: "/threat", label: "Threat Lens", icon: "grain", arrow: "arrow_outward" },
];

export default function LandingPage() {
  const [phase, setPhase] = useState("loading");
  const [loaderVisible, setLoaderVisible] = useState(true);
  const loaderPanelRef = useRef(null);
  const loaderSvgRef = useRef(null);
  const loaderCounterRef = useRef(null);
  const loaderLabelRef = useRef(null);

  const loaderRefs = useMemo(
    () => ({
      loaderPanel: loaderPanelRef,
      loaderSvg: loaderSvgRef,
      loaderCounter: loaderCounterRef,
      loaderLabel: loaderLabelRef,
    }),
    []
  );

  const handleReady = useCallback(() => {
    setPhase("ready");
    if (loaderPanelRef.current) {
      loaderPanelRef.current.style.opacity = "0";
      window.setTimeout(() => setLoaderVisible(false), 650);
    }
  }, []);

  useEffect(() => {
    const t = window.setTimeout(() => {
      if (phase === "loading") handleReady();
    }, 28_000);
    return () => window.clearTimeout(t);
  }, [phase, handleReady]);

  return (
    <div className="landing-root" data-phase={phase}>
      <div className="landing-vignette" />
      <BotanicalHeroStage loaderRefs={loaderRefs} onReady={handleReady} />

      <header className="landing-nav">
        <Link to="/" className="landing-brand">
          HemoShield
        </Link>
      </header>

      {loaderVisible ? (
        <div ref={loaderPanelRef} className="landing-loader" aria-live="polite" aria-busy={phase === "loading"}>
          <svg ref={loaderSvgRef} className="landing-loader-ring" viewBox="-110 -110 220 220" />
          <div ref={loaderCounterRef} className="landing-loader-counter">
            000
          </div>
          <div ref={loaderLabelRef} className="landing-loader-label">
            66,000 dots
          </div>
        </div>
      ) : null}

      <main className="landing-hero">
        <section className="landing-hero-left">
          <h1 className="landing-headline">
            Your Identity Can Be Faked.
            <br />
            <span style={{ color: "var(--color-dots)", fontWeight: 300 }}>Your Digital Trust Shouldn&apos;t Be.</span>
          </h1>
          <p className="landing-description">
            AI can manipulate faces, clone voices, and disguise malicious digital content. Our platform detects deepfake
            video impersonation through facial blood-flow analysis, identifies AI-generated voices through audio
            authenticity analysis, and uncovers cyber threats by scanning suspicious links, QR codes, and files.
          </p>
          <div className="landing-module-grid">
            {MODULES.map(({ to, label, icon, arrow }) => (
              <Link key={to} to={to} className="landing-module-cta">
                <div className="landing-module-cta-row">
                  <span className="material-symbols-outlined text-[18px]">{icon}</span>
                  <span className="material-symbols-outlined text-base">{arrow}</span>
                </div>
                <span className="landing-module-cta-label">{label}</span>
              </Link>
            ))}
          </div>
        </section>
      </main>
    </div>
  );
}